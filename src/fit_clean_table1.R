# Select on the validation sample, freeze weights, and leave test evaluation to Python.
library(parallel)
library(lars)
root <- normalizePath(".")
out <- file.path(root,"data/cache/reference")
source(file.path(root,"original/code/2_AP_Pruning/lasso.R"))
source("src/design.R")
l2 <- 0.1^ridge_power
workers <- as.integer(Sys.getenv("AP_WORKERS","6"))
make_moments <- function(x, scale, means_grid) {
  z <- sweep(x,2,scale,"*")
  mu <- colMeans(z)
  e <- eigen(cov(z),symmetric=TRUE)
  keep <- seq_len(min(nrow(z),length(mu),sum(e$values > 1e-10)))
  v <- e$vectors[,keep,drop=FALSE]
  D <- e$values[keep]
  # Same spectral factors and truncated space as lasso_valid_par_full.R.
  s <- (v %*% diag(sqrt(D))) %*% t(v)
  invs <- (v %*% diag(1/sqrt(D))) %*% t(v)
  m <- outer(mu,rep(1,length(means_grid))) + outer(rep(mean(mu),length(mu)),means_grid)
  list(s=s, y=invs %*% m)
}

solve_ridge <- function(moment, j, indices, counts, scale, valid=NULL) {
  p <- ncol(moment$s)
  aug <- rbind(moment$s, diag(sqrt(l2[j]),p))
  gram <- t(aug) %*% aug
  # The original helper calls lars with no standardization. Cache its identical
  # Gram matrix across means. Only the first path row at each target K is used.
  local_lasso <- lasso
  environment(local_lasso) <- environment()
  lars <- function(x,y,...) lars::lars(x,y,...,Gram=gram,max.steps=max_steps)
  fits <- list()
  for (i in indices) {
    max_steps <- min(96L,8L*p)
    repeat {
      path <- local_lasso(moment$s,moment$y[,i],l2[j],kmin=1,kmax=max(counts))
      if (all(counts %in% path[[2]])) break
      if (max_steps >= 8L*p) stop(sprintf("Missing K at grid %d,%d",i,j))
      max_steps <- min(2L*max_steps,8L*p)
    }
    for (k in counts) {
      b <- path[[1]][match(k,path[[2]]),] * scale
      b <- b/abs(sum(b))
      stopifnot(sum(b!=0)==k,all(is.finite(b)))
      rv <- if (is.null(valid)) NULL else as.numeric(valid %*% b)
      fits[[length(fits)+1L]] <- list(i=i,j=j,k=k,w=b,score=if(is.null(rv)) NA_real_ else mean(rv)/sd(rv))
    }
  }
  fits
}

fit <- function(kind, counts) {
  # Never load the 276 test rows into the optimizer.
  x <- as.matrix(read.csv(file.path(out,paste0(kind,".csv")),nrows=n_refit,check.names=FALSE))
  stopifnot(nrow(x)==n_refit,all(is.finite(x)))
  adj <- if (kind=="tree") 2^(-(nchar(colnames(x))-7)/2) else rep(1,ncol(x))
  names(adj) <- colnames(x)
  train <- x[train_rows,,drop=FALSE]
  valid <- x[valid_rows,,drop=FALSE]
  moments <- make_moments(train,adj,l0)
  groups <- mclapply(seq_along(l2),function(j) solve_ridge(moments,j,seq_along(l0),counts,adj,valid),
                     mc.cores=workers,mc.preschedule=FALSE)
  stopifnot(!any(vapply(groups,inherits,logical(1),"try-error")))
  grid <- do.call(c,groups)
  scores <- do.call(rbind,lapply(grid,function(a)
    data.frame(k=a$k,i=a$i,j=a$j,lambda0=l0[a$i],lambda2=l2[a$j],validation_sr=a$score)))
  write.csv(scores,file.path(out,paste0(kind,"_validation.csv")),row.names=FALSE)
  full <- make_moments(x,adj,l0)
  selections <- list()
  for (k in counts) {
    rows <- which(scores$k==k)
    best <- rows[scores$validation_sr[rows]==max(scores$validation_sr[rows])]
    if (length(best)!=1) stop("Tied validation optima: inspect before reading test data")
    sol <- grid[[best]]
    refit <- solve_ridge(full,sol$j,sol$i,k,adj)[[1]]
    for (tag in c("train240","refit360")) {
      b <- if (tag=="train240") sol$w else refit$w
      keep <- b!=0
      selections[[length(selections)+1L]] <- data.frame(kind=kind,k=k,window=tag,
        lambda0=l0[sol$i],lambda2=l2[sol$j],validation_sr=sol$score,
        node=names(adj)[keep],weight=as.numeric(b[keep]))
    }
  }
  write.csv(do.call(rbind,selections),file.path(out,paste0(kind,"_weights.csv")),row.names=FALSE)
}

args <- commandArgs(trailingOnly=TRUE)
if (identical(args,"smoke")) {
  archive <- "original/demo/Data.zip"
  pre <- "ts_portfolio/LME_OP_Investment/excess_ports.csv"
  x <- as.matrix(read.csv(unz(archive,pre),nrows=n_refit))
  adj <- rep(1,ncol(x))
  moment <- make_moments(x[train_rows,],adj,l0)
  fitted <- solve_ridge(moment,1,19,32,adj,x[valid_rows,])[[1]]
  path <- read.csv(unz(archive,"TSGridSearch/LME_OP_Investment/results_cv_3_l0_19_l2_1.csv"))
  ref <- path[which(path$portsN==32)[1],]
  stopifnot(max(abs(fitted$w-as.numeric(unlist(ref[-(1:4)]))))<1e-7,abs(fitted$score-ref$valid_SR)<1e-8)
  cat("Original lars on archived TS32 agrees in coefficients and validation SR.\n")
  x <- as.matrix(read.csv(unz(archive,"tree_portfolio_quantile/LME_OP_Investment/level_all_excess_combined_filtered.csv"),
                          nrows=n_refit))
  adj <- 2^(-(nchar(colnames(x))-7)/2)
  moment <- make_moments(x[train_rows,],adj,l0)
  results <- solve_ridge(moment,13,4,c(10L,40L),adj,x[valid_rows,])
  path <- read.csv(unz(archive,"TreeGridSearch/LME_OP_Investment/results_cv_3_l0_4_l2_13.csv"))
  for (sol in results) {
    ref <- path[which(path$portsN==sol$k)[1],]
    diff <- max(abs(sol$w-as.numeric(unlist(ref[-(1:4)]))))
    cat("Archived AP tree K",sol$k,"max coefficient difference",diff,"\n")
    stopifnot(diff<1e-6,abs(sol$score-ref$valid_SR)<1e-8)
  }
} else {
  for (kind in c("ts32","ts64","tree")) {
    fit(kind,switch(kind,tree=c(10L,40L),ts32=32L,ts64=64L))
  }
}
