# Gram and projected means are sufficient for the author's unstandardized LARS step.
# Only coefficients are used from the lars object. Its internal RSS is not an output.
suppressPackageStartupMessages(library(lars))
base <- "data/cache/cross_sections"
paths <- read.csv("data/cache/reference/tree_paths.csv")
source("src/design.R")
l2 <- 10^(-ridge_power)
read_ports <- function(d,name) {
  f <- file.path(d,paste0(name,".bin"))
  matrix(readBin(f,double(),n=file.size(f)/8),nrow=636)
}
moment <- function(x,s) {
  z <- sweep(x,2,s,"*")
  mu <- colMeans(z)
  # Thin SVD of centered data. The original eigencut is on sample covariance.
  v <- svd(scale(z,TRUE,FALSE)/sqrt(nrow(z)-1),nu=0)
  ok <- v$d^2>1e-10
  V <- v$v[,ok,drop=FALSE]
  Z <- sweep(V,2,v$d[ok],"*")
  list(G=tcrossprod(Z),h=as.vector(V%*%crossprod(V,mu)),c=as.vector(V%*%colSums(V))*mean(mu))
}
path_at <- function(G,h,counts,scale) {
  p <- length(h)
  cap <- min(2*max(counts)+12,8*p)
  repeat {
    # With Gram supplied and no normalization/intercept, lars uses x only for
    # dimensions, X'y and post-fit diagnostics. Reproduce X'y exactly in row 1.
    n <- min(p,cap+1)
    design <- matrix(0,n,p); design[1,] <- h
    fit <- lars(design,c(1,rep(0,n-1)),type="lasso",Gram=G,
                intercept=FALSE,normalize=FALSE,max.steps=cap)
    k <- rowSums(fit$beta!=0)
    ix <- match(counts,k)
    if(all(!is.na(ix)) || cap>=8*p || nrow(fit$beta)<cap+1) break
    cap <- min(2*cap,8*p)
  }
  b <- sweep(fit$beta[ix,,drop=FALSE],2,scale,"*")
  b/abs(rowSums(b))
}
sr <- function(x) colMeans(x)/apply(x,2,sd)
fit <- function(d,label,x,s,counts,idx=seq_len(ncol(x)),vonly=FALSE,heat=FALSE,
                train=train_rows,validation=valid_rows,refit=seq_len(n_refit)) {
  dest <- file.path(d,paste0(label,"_weights.csv"))
  if(file.exists(dest))return()
  a <- moment(x[train,,drop=FALSE],s); b <- moment(x[refit,,drop=FALSE],s)
  means <- if(vonly) Inf else l0
  scores <- list(); heatrows <- list()
  for(j in seq_along(l2)) {
    G <- a$G; diag(G) <- diag(G)+l2[j]
    if(heat){H <- b$G;diag(H)<-diag(H)+l2[j]}
    for(i in seq_along(means)){
      h <- if(vonly) a$c else a$h+means[i]*a$c
      w <- path_at(G,h,counts,s)
      r <- x[validation,,drop=FALSE]%*%t(w)
      scores[[length(scores)+1]] <- data.frame(k=counts,i,j,lambda0=means[i],lambda2=l2[j],valid=sr(r))
      if(heat){
        wfull <- path_at(H,b$h+means[i]*b$c,10,s)
        heatrows[[length(heatrows)+1]] <- data.frame(i,j,test=sr(x[361:636,,drop=FALSE]%*%t(wfull)))
      }
    }
  }
  grid <- do.call(rbind,scores)
  write.csv(grid,file.path(d,paste0(label,"_grid.csv")),row.names=FALSE)
  if(heat) write.csv(do.call(rbind,heatrows),file.path(d,"tree_heat_test.csv"),row.names=FALSE)
  wins <- do.call(rbind,lapply(counts,function(k){
    vals <- grid[grid$k==k & is.finite(grid$valid),]
    if(!nrow(vals))stop(paste("Missing validation path",label,k))
    vals[which.max(vals$valid),]
  }))
  weights <- list()
  for(j in unique(wins$j)){
    G <- b$G; diag(G) <- diag(G)+l2[j]
    for(i in unique(wins$i[wins$j==j])){
      u <- wins[wins$j==j & wins$i==i,]
      h <- if(vonly) b$c else b$h+means[i]*b$c
      w <- path_at(G,h,u$k,s)
      for(t in seq_len(nrow(u))){
        v <- w[t,]; stopifnot(all(is.finite(v))); nz <- which(v!=0)
        weights[[length(weights)+1]] <- data.frame(u[t,],idx=idx[nz],weight=v[nz],row.names=NULL)
      }
    }
  }
  tmp <- paste0(dest,".tmp");write.csv(do.call(rbind,weights),tmp,row.names=FALSE);stopifnot(file.rename(tmp,dest))
}
run_group <- function(id) {
  d <- file.path(base,sprintf("g%02d",id)); stopifnot(file.exists(file.path(d,"verified")))
  tree <- read_ports(d,"tree"); s <- 2^(-paths$depth/2)
  for(name in c("ts32","ts64")){
    x <- read_ports(d,name)
    if(id==16 && !file.exists(file.path(d,paste0(name,"_weights.csv")))){
      # The Table I fits already exist for these TS portfolios.
      orig <- file.path("data/cache/reference",paste0(name,"_weights.csv"))
      w <- subset(read.csv(orig),window=="refit360")
      g <- read.csv(file.path("data/cache/reference",paste0(name,"_validation.csv")))
      names(g)[names(g)=="validation_sr"] <- "valid"
      win <- g[which.max(g$valid),]
      dest <- data.frame(win[rep(1,nrow(w)),],idx=as.integer(sub("V","",w$node)),weight=w$weight)
      write.csv(g,file.path(d,paste0(name,"_grid.csv")),row.names=FALSE)
      write.csv(dest,file.path(d,paste0(name,"_weights.csv")),row.names=FALSE)
    } else fit(d,name,x,rep(1,ncol(x)),ncol(x))
  }
  u <- which(vapply(strsplit(as.character(paths$split_variables),"/",fixed=TRUE),
        function(w) length(unique(w))<=1,logical(1)))
  if(id<=36)fit(d,"nointer",tree[,u],s[u],c(10,40),u)
  fit(d,"tree",tree,s,if(id==16)5:50 else c(10,40),heat=id==16)
  if(id<=36)fit(d,"vtree",tree,s,c(10,40),vonly=TRUE)
}
if(sys.nframe()==0){
 for(id in as.integer(commandArgs(TRUE))) run_group(id)
}
