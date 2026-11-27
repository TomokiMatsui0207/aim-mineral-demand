# Run in R console: source(file.choose(), encoding="UTF-8")
# Select this R script, then comparison40_data.csv from this recalculation.
args <- commandArgs(trailingOnly=TRUE)
csv <- if(length(args)) args[1] else file.choose()
d <- read.csv(csv,stringsAsFactors=FALSE)
stopifnot(nrow(d)==160,!anyDuplicated(d[c("Scenario","End","Mineral")]))
out <- if(length(args)>1) args[2] else file.path(dirname(csv),"large_text_figures")
dir.create(out,recursive=TRUE,showWarnings=FALSE)
valid <- !(toupper(as.character(d$Scope_mismatch)) %in% c("TRUE","T","1"))
for(ref in c("Reserve","Resource")) {
 v <- d[[paste0(ref,"_reference_t")]]
 d[[paste0(ref,"_pct")]] <- ifelse(valid & is.finite(v) & v>0,100*d$Primary_t/v,NA_real_)
}
write.csv(d,file.path(out,"percentage_data.csv"),row.names=FALSE,na="")
elements<-sort(unique(d$Mineral));groups<-split(elements,ceiling(seq_along(elements)/20))
scenarios<-c("Baseline","300C");colors<-c("#186B9C","#C27622")
draw<-function(year,group) {
 es<-groups[[group]];y<-seq_along(es)
 par(mfrow=c(1,2),cex=1,mai=c(.42,.52,.44,.32),omi=c(.6,0,.48,.03),las=1,mgp=c(1.6,.35,0),tcl=-.15)
 for(ref in c("Reserve","Resource")) {
  col<-paste0(ref,"_pct");values<-d[d$End==year & d$Mineral %in% es,col];values<-values[is.finite(values)]
  ticks<-pretty(c(0,max(c(120,values*1.08))),n=5);ticks<-ticks[ticks>=0];xmax<-max(ticks)
  plot(NA,xlim=c(0,xmax),ylim=c(length(es)+.48,.52),xaxs="i",axes=FALSE,xlab="",ylab="",main=if(ref=="Reserve") "Demand / reserve reference (%)" else "Demand / resource reference (%)",cex.main=1.0,cex.lab=1.0)
  abline(h=y,v=ticks,col="#EEEEEE");abline(v=100,col="#B22222",lty=2,lwd=1.5)
  axis(1,at=ticks,labels=paste0(format(ticks,scientific=FALSE,trim=TRUE,big.mark=","),"%"),cex.axis=.9)
  axis(2,at=y,labels=es,tick=FALSE,cex.axis=1.1)
  for(i in 1:2) {
   z<-d[d$Scenario==scenarios[i]&d$End==year,];z<-z[match(es,z$Mineral),];x<-z[[col]];off<-c(-.14,.14)[i];ok<-is.finite(x)&x>=0
   segments(0,y[ok]+off,x[ok],y[ok]+off,col=colors[i],lwd=2.7)
   points(x[ok],y[ok]+off,pch=c(16,17)[i],col=colors[i],cex=1.0)
  }
  box(bty="l")
 }
 mtext(paste0("Cumulative demand after recycling: 2020-",year),side=3,outer=TRUE,line=.35,font=2,cex=1.25)
 par(fig=c(0,1,0,1),new=TRUE,mar=rep(0,4),oma=rep(0,4));plot.new();plot.window(xlim=c(0,1),ylim=c(0,1),xaxs="i",yaxs="i")
 legend(.5,.027,xjust=.5,yjust=.5,legend=c("Baseline","300C","100%"),col=c(colors,"#B22222"),pch=c(16,17,NA),lty=c(NA,NA,2),horiz=TRUE,bty="n",cex=1.0)
}
pdf(file.path(out,"rounded_recycling_4figures.pdf"),width=13,height=8,pointsize=16,useDingbats=FALSE)
for(year in c(2050,2100)) for(group in 1:2) draw(year,group)
dev.off()
for(year in c(2050,2100)) for(group in 1:2) {
 es<-groups[[group]];name<-paste0(year,"_Ti10_V0_",es[1],"-",tail(es,1))
 png(file.path(out,paste0(name,".png")),width=3250,height=2000,res=250,pointsize=16);draw(year,group);dev.off()
}
writeLines(capture.output(sessionInfo()),file.path(out,"R_sessionInfo.txt"))
cat("Saved:",normalizePath(out),"\n")
