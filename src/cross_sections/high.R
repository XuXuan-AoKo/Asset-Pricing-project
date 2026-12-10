source("src/cross_sections/fit.R")
d <- file.path(base,"high")
for(label in commandArgs(TRUE)){
 x <- read_ports(d,label)
 # Aggregated portfolios already went through within-tree selection. Columns are tradable returns.
 fit(d,label,x,rep(1,ncol(x)),5:50)
}
