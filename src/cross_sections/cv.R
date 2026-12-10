source("src/cross_sections/fit.R")
fac <- read.csv(unz("original/demo/Data.zip","factor/tradable_factors.csv"),check.names=FALSE)[,2:12]
for(id in as.integer(commandArgs(TRUE))){
 d <- file.path(base,sprintf("g%02d",id))
 if(!file.exists(file.path(d,"checked")))next
 for(name in c("ts32","ts64","tree")){
  output <- file.path(d,paste0("cv_",name,".csv"))
  if(file.exists(output))next
  x <- read_ports(d,name); target <- if(name=="tree")40 else ncol(x)
  s <- if(name=="tree") 2^(-paths$depth/2) else rep(1,target)
  scores <- list()
  for(fold in 1:3){
    tr <- ((fold-1)*212+1):(fold*212); te <- setdiff(1:636,tr)
    m <- moment(x[tr,,drop=FALSE],s)
    X <- cbind(1,as.matrix(fac[te,])); inv <- solve(crossprod(X))
    for(j in seq_along(l2)){
      G <- m$G;diag(G)<-diag(G)+l2[j]
      for(i in seq_along(l0)){
        h <- m$h + l0[i]*m$c
        w <- if(name=="tree") as.vector(path_at(G,h,target,s)) else as.vector(solve(G,h))
        y <- as.vector(x[te,,drop=FALSE]%*%w)
        b <- inv%*%crossprod(X,y); err <- y-X%*%b
        stat <- b[1]/sqrt(sum(err^2)/(length(te)-ncol(X))*inv[1,1])
        scores[[length(scores)+1]] <- c(fold,i,j,mean(y)/sd(y),stat)
      }
    }
  }
  res <- as.data.frame(do.call(rbind,scores));names(res)<-c("fold","i","j","sr","t")
  write.csv(res,paste0(output,".tmp"),row.names=FALSE);file.rename(paste0(output,".tmp"),output)
 }
}
