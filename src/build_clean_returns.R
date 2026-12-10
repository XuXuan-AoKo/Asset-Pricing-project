# Run from the project root. Call the authors' node assignment and TS functions.
library(dplyr)
library(parallel)
source("original/code/1_Portfolio_Creation/Tree_Portfolio_Creation/tree_portfolio_helper.R")
load_ts <- function(name) {
  env <- new.env(parent = globalenv())
  sys.source(paste0("original/code/1_Portfolio_Creation/Triple_Sort_Portfolio_Creation/TripleSort",
                    name, "_Portfolios.R"), envir = env)
  env$triple_sort_helper
}
ts32 <- load_ts(32)
ts64 <- load_ts(64)
features <- c("LME", "OP", "Investment")
orders <- as.matrix(expand.grid(rep(list(1:3), 4)))
output <- "data/cache/reference"
dir.create(file.path(output, "years"), showWarnings = FALSE)
archive <- "original/demo/Data.zip"
rf <- read.csv(unz(archive, "factor/rf_factor.csv"), header = FALSE)[[1]] / 100

# Step3 keeps the earliest tree containing a given prefix. Here prefix identity is
# structural, so no post-training returns are used to decide which columns exist.
spec <- vector("list", nrow(orders))
seen <- character()
for (i in seq_len(nrow(orders))) {
  id <- paste0(orders[i,], collapse = "")
  depths <- integer()
  for (d in 0:4) {
    prefix <- substr(id, 1, d)
    if (prefix %in% seen || (d == 4 && length(unique(orders[i,])) == 1)) next
    depths <- c(depths, d)
    seen <- c(seen, prefix)
  }
  spec[[i]] <- depths
}

build_year <- function(year) {
  filename <- file.path(output, "years", paste0(year, ".rds"))
  stocks <- read.csv(file.path(output, "annual/LME_OP_Investment", paste0("y",year,".csv")))
  stopifnot(all(stocks$yy == year), all(stocks$date %/% 100 == year*100 + stocks$mm))
  tree <- list()
  for (i in seq_len(nrow(orders))) {
    depths <- spec[[i]]
    if (!length(depths)) next
    split <- tree_portfolio_y(stocks, features[orders[i,]], 4, 2)
    code <- integer(nrow(split))
    id <- paste0(orders[i,], collapse = "")
    for (d in 0:4) {
      if (d > 0) code <- 2L*code + split[[as.character(d)]] - 1L
      if (!d %in% depths) next
      # Same value-weighted return as the helper's ret %*% size / sum(size).
      ng <- 2^d
      group <- 1L + code + ng*(split$mm-1L)
      amounts <- rowsum(cbind(split$ret*split$size, split$size),group)
      stopifnot(nrow(amounts) == 12*ng)
      rets <- matrix(amounts[,1]/amounts[,2], nrow = 12, byrow = TRUE)
      paths <- vapply(0:(ng-1), function(k) {
        digits <- if (d == 0) integer() else rev(as.integer(intToBits(k))[seq_len(d)])+1L
        paste0(c(1L,digits), collapse = "")
      }, character(1))
      colnames(rets) <- paste0("X",id,".",paths)
      tree[[length(tree)+1]] <- rets
    }
  }
  rates <- rf[(year-1964)*12+1:12]
  excess_ts <- function(helper) {
    x <- t(helper(stocks,features[1],features[2],features[3])) - rates
    x[is.na(x)] <- 0
    colnames(x) <- paste0("V",seq_len(ncol(x)))
    x
  }
  result <- list(tree=do.call(cbind,tree)-rates, ts32=excess_ts(ts32), ts64=excess_ts(ts64))
  stopifnot(ncol(result$tree)==1507, all(is.finite(result$tree)))
  tmp <- paste0(filename,".tmp")
  saveRDS(result,tmp)
  stopifnot(file.rename(tmp,filename))
  filename
}

args <- commandArgs(trailingOnly=TRUE)
workers <- as.integer(Sys.getenv("AP_WORKERS","6"))
years <- if (length(args)) as.integer(args) else 1964:2016
files <- mclapply(years, build_year, mc.cores=workers, mc.preschedule=FALSE)
stopifnot(all(file.exists(unlist(files))))
if (identical(years,1964:2016)) {
  blocks <- lapply(files,readRDS)
  for (kind in names(blocks[[1]])) {
    x <- do.call(rbind,lapply(blocks,"[[",kind))
    stopifnot(nrow(x) == 636)
    write.csv(x,file.path(output,paste0(kind,".csv")),row.names=FALSE)
  }
}
