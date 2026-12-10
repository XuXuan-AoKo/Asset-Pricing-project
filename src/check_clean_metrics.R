# Independent check with the authors' own OLS and cross-sectional statistics.
out <- "data/cache/reference"
metrics <- read.csv(file.path(out,"metrics.csv"),stringsAsFactors=FALSE)
f <- read.csv(unz("original/demo/Data.zip","factor/tradable_factors.csv"),check.names=FALSE)
factors <- c("Date","Mkt-RF","LME","BEME","r12_2","OP","Investment",
             "ST_REV","LT_REV","AC","IdioVol","Lturnover","rf")
temp <- paste0(tempdir(),"/")
write.csv(f[,factors],paste0(temp,"tradable_factors.csv"),row.names=FALSE)
sdf <- new.env(parent=globalenv())
xs <- new.env(parent=globalenv())
sys.source("original/code/3_Metrics_Collection/SDF_TimeSeries_Regressions.R",sdf)
suppressWarnings(suppressPackageStartupMessages(sys.source("original/code/4_Plots/FigureC8ab_XSR2.R",xs)))
models <- c("FF3","FF5","XSF","FF11")
for (kind in c("tree","ts32","ts64")) {
  weights <- read.csv(file.path(out,paste0(kind,"_weights.csv")))
  all_ports <- read.csv(file.path(out,paste0(kind,".csv")),check.names=FALSE)
  for (key in split(weights,list(weights$window,weights$k),drop=TRUE)) {
    sub <- all_ports[,key$node]
    r <- as.numeric(as.matrix(sub[361:636,]) %*% key$weight)
    a <- sdf$compute_Statistics(r/mean(r),temp,as.numeric(c(2,3,6,7)))
    b <- xs$compute_Statistics(sub,temp,as.numeric(c(2,3,6,7)),361,636)
    use <- metrics[metrics$window==key$window[1] & metrics$n_assets==key$k[1] &
                   metrics$factor_spec=="by_name",]
    extract <- function(metric) {
      v <- use[use$metric==metric,]
      v$value[match(models,v$factor_model)]
    }
    stopifnot(max(abs(extract("alpha")-a[1:4])) < 1e-9)
    stopifnot(max(abs(extract("t_alpha")-a[9:12])) < 1e-9)
    stopifnot(max(abs(extract("xs_r2_adj")-100*b[[2]][9:12]),na.rm=TRUE) < 1e-8)
  }
}
cat("All available clean alphas, t-statistics and adjusted XS-R2 agree with original R functions.\n")
