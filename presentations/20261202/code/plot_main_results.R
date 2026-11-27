# In R console: source(file.choose(), encoding="UTF-8"), then select comparison40_data.csv.
args<-commandArgs(trailingOnly=TRUE)
csv<-if(length(args))args[1] else file.choose()
out<-if(length(args)>1)args[2] else file.path(dirname(csv),"time_comparison_figures")
dir.create(out,recursive=TRUE,showWarnings=FALSE)
d<-read.csv(csv,stringsAsFactors=FALSE)
stopifnot(nrow(d)==160,!anyDuplicated(d[c("Scenario","End","Mineral")]))
es<-c("Li","Co","Ir","Cu","Se");scs<-c("Baseline","300C");yrs<-c(2050,2100);cols<-c("#3986B3","#D27C24")
q<-d[d$Mineral %in% es,]
for(ref in c("Reserve","Resource"))q[[paste0(ref,"_pct")]]<-100*q$Primary_t/q[[paste0(ref,"_reference_t")]]
write.csv(q,file.path(out,"selected_time_comparison.csv"),row.names=FALSE)
page<-function(ref){
 v<-q[[paste0(ref,"_pct")]];ticks<-pretty(c(0,max(v)*1.2),n=4);xmax<-max(ticks)
 par(mfrow=c(1,2),cex=1,mai=c(.43,.6,.42,.35),omi=c(.47,0,.43,0),las=1,mgp=c(1.5,.35,0),tcl=-.15)
 for(sc in scs){
  y<-seq_along(es)
  plot(NA,xlim=c(0,xmax),ylim=c(5.5,.5),xaxs="i",axes=FALSE,xlab="",ylab="",main=sc,cex.main=1.1)
  abline(h=y,v=ticks,col="#EEEEEE");abline(v=100,col="#A52222",lty=2,lwd=1.6)
  axis(1,at=ticks,labels=paste0(format(ticks,trim=TRUE,scientific=FALSE,big.mark=","),"%"),cex.axis=.9)
  axis(2,at=y,labels=es,tick=FALSE,cex.axis=1.2)
  for(i in 1:2){
   z<-q[q$Scenario==sc&q$End==yrs[i],];z<-z[match(es,z$Mineral),];x<-z[[paste0(ref,"_pct")]];yy<-y+c(-.14,.14)[i]
   segments(0,yy,x,yy,col=cols[i],lwd=3);points(x,yy,pch=c(16,17)[i],col=cols[i],cex=1.1)
   text(x+.022*xmax,yy,paste0(round(x),"%"),adj=0,cex=.88,col=cols[i])
  };box(bty="l")
 }
 mtext(paste0("Cumulative demand / ",tolower(ref)," reference (%)"),side=3,outer=TRUE,line=.3,font=2,cex=1.05)
 par(fig=c(0,1,0,1),new=TRUE,mar=rep(0,4),oma=rep(0,4));plot.new();plot.window(xlim=c(0,1),ylim=c(0,1),xaxs="i",yaxs="i")
 legend(.5,.037,xjust=.5,yjust=.5,legend=c("2020-2050","2020-2100","100%"),col=c(cols,"#A52222"),pch=c(16,17,NA),lty=c(NA,NA,2),horiz=TRUE,bty="n",cex=.88)
}
sector<-function(){
 z<-q[q$Scenario=="300C"&q$End==2100,];z<-z[match(es,z$Mineral),]
 ns<-c("Power","Storage","Vehicles","Grid","Hydrogen","Other");labs<-c("Power","Stationary batteries","Vehicles","Grid","Hydrogen production","Other economy")
 a<-t(as.matrix(z[paste0(ns,"_t")])/z$Product_t*100)
 stopifnot(max(abs(colSums(a)-100))<1e-7)
 palette<-c("#7D9BAA","#77C9B8","#2776AD","#B2BF65","#D27C24","#A9A9AF")
 par(mfrow=c(1,1),cex=1,mai=c(.5,.63,.55,.38),omi=c(.68,0,0,0),las=1,mgp=c(1.4,.4,0))
 bp<-barplot(a[,5:1,drop=FALSE],horiz=TRUE,col=palette,border=NA,xlim=c(0,102),names.arg=rev(es),axes=FALSE,cex.names=1.2,main="Manufacturing demand by sector: 300C, 2020-2100",cex.main=1.0)
 axis(1,at=seq(0,100,25),labels=paste0(seq(0,100,25),"%"),cex.axis=.9)
 for(i in 1:5){v<-a[,6-i];j<-which.max(v);text(sum(v[seq_len(j)])-v[j]/2,bp[i],paste0(round(v[j]),"%"),cex=1,col=if(j==3)"white" else "#202020")}
 box(bty="l")
 par(fig=c(0,1,0,1),new=TRUE,mar=rep(0,4),oma=rep(0,4));plot.new();plot.window(xlim=c(0,1),ylim=c(0,1),xaxs="i",yaxs="i")
 legend(.5,.055,xjust=.5,yjust=.5,legend=labs,fill=palette,border=NA,ncol=3,bty="n",cex=.78)
}
pdf(file.path(out,"results_time_comparison.pdf"),width=10,height=5.5,pointsize=16,useDingbats=FALSE)
page("Reserve");page("Resource");sector();dev.off()
for(ref in c("Reserve","Resource")){
 png(file.path(out,paste0("time_comparison_",ref,".png")),width=2500,height=1375,res=250,pointsize=16);page(ref);dev.off()
}
png(file.path(out,"sector_drivers.png"),width=2500,height=1375,res=250,pointsize=16);sector();dev.off()
writeLines(capture.output(sessionInfo()),file.path(out,"R_sessionInfo.txt"))
