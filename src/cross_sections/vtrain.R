source("src/cross_sections/fit.R")
for (i in 1:36){
 d<-file.path(base,sprintf("g%02d",i)); dest<-file.path(d,"vtrain.csv")
 if(file.exists(dest))next
 ww<-read.csv(file.path(d,"vtree_weights.csv")); x<-read_ports(d,"tree")
 s<-2^(-paths$depth/2);m<-moment(x[1:240,],s)
 sol<-list()
 for(k in c(10,40)){
  G<-m$G;diag(G)<-diag(G)+ww$lambda2[match(k,ww$k)]
  w<-path_at(G,m$c,k,s);sol[[as.character(k)]]<-data.frame(k,idx=which(w[1,]!=0))
 }
 write.csv(do.call(rbind,sol),dest,row.names=FALSE)
}
