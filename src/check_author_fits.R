# After validation is frozen, rerun the unmodified R entry point at its winners.
root <- normalizePath(".")
out <- file.path(root,"data/cache/reference")
setwd(file.path(root,"original/code"))
source("2_AP_Pruning/AP_Pruning.R")
features <- c("LME","BEME","r12_2","OP","Investment","ST_Rev","LT_Rev","AC","IdioVol","LTurnover")
subdir <- "LME_OP_Investment"
input <- file.path(tempdir(),"input","")
dir.create(file.path(input,subdir),recursive=TRUE)
results <- list()
for (kind in c("ts32","ts64","tree")) {
  frozen <- read.csv(file.path(out,paste0(kind,"_weights.csv")),stringsAsFactors=FALSE)
  stopifnot(file.symlink(file.path(out,paste0(kind,".csv")),file.path(input,subdir,paste0(kind,".csv"))))
  columns <- names(read.csv(file.path(out,paste0(kind,".csv")),nrows=0))
  for (k in unique(frozen$k)) {
    w <- frozen[frozen$k==k,]
    destination <- file.path(tempdir(),paste0(kind,k),"")
    dir.create(destination)
    AP_Pruning(features,4,5,input,paste0("/",kind,".csv"),destination,360,3,FALSE,
               if (kind=="tree") 50 else k,FALSE,1,kind=="tree",unique(w$lambda0),unique(w$lambda2))
    for (tag in c("cv_3","full")) {
      path <- read.csv(file.path(destination,subdir,paste0("results_",tag,"_l0_1_l2_1.csv")))
      ref <- path[which(path$portsN==k)[1],]
      orig <- unlist(ref[seq.int(match("portsN",names(ref))+1,ncol(ref))],use.names=FALSE)
      window <- if(tag=="cv_3") "train240" else "refit360"
      sol <- w[w$window==window,]
      b <- setNames(numeric(length(columns)),columns)
      b[sol$node] <- sol$weight
      stopifnot(identical(which(orig!=0),unname(which(b!=0))))
      delta <- max(abs(b-orig))
      stopifnot(delta<1e-7)
      results[[length(results)+1L]] <- data.frame(kind,k,window,max_abs_weight_delta=delta,
                                                   original_test_sr=ref$test_SR)
    }
  }
}
write.csv(do.call(rbind,results),file.path(out,"original_R_winner_checks.csv"),row.names=FALSE)
