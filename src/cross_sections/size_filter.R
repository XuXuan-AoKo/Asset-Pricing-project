source("src/cross_sections/fit.R")
src <- file.path(base,"g16"); d <- file.path(base,if ("within" %in% commandArgs(TRUE)) "size_filter_within" else "size_filter"); dir.create(d,showWarnings=FALSE)
for(kind in c("ts32","ts64","tree")){
 idx <- scan(file.path(d,paste0(kind,"_keep.txt")),quiet=TRUE)
 x <- read_ports(src,kind)[,idx,drop=FALSE]
 s <- if(kind=="tree") 2^(-paths$depth[idx]/2) else rep(1,length(idx))
 fit(d,kind,x,s,if(kind=="tree") c(10,40) else ncol(x),idx)
}
