source("src/cross_sections/fit.R")
d<-file.path(base,"high")
for(k0 in c(10,40)){
 label<-paste0("vtree",k0);x<-read_ports(d,label);s<-rep(1,ncol(x));tag<-paste0(label,"_selection")
 fit(d,tag,x,s,5:50,vonly=TRUE)
 w<-read.csv(file.path(d,paste0(tag,"_weights.csv"))); m<-moment(x[1:240,],s)
 train<-list()
 for(l in unique(w$lambda2)){
  G<-m$G;diag(G)<-diag(G)+l;kk<-unique(w$k[w$lambda2==l])
  b<-path_at(G,m$c,kk,s)
  for(t in seq_along(kk))train[[length(train)+1]]<-data.frame(k=kk[t],idx=which(b[t,]!=0))
 }
 write.csv(do.call(rbind,train),file.path(d,paste0(tag,"_train.csv")),row.names=FALSE)
}
