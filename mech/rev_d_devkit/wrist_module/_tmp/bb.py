import Part,sys
for f in ["neurband_d_devkit","neurband_d_afe"]:
    s=Part.read("mech/rev_d_devkit/wrist_module/%s.board.step"%f)
    print(f,len(s.Solids),s.BoundBox)
    big=max(s.Solids,key=lambda x:x.Volume); print(" board",big.BoundBox)
    for so in s.Solids:
        b=so.BoundBox
        if (b.ZLength>0.7 or b.ZMin<-0.01) and so.Volume<big.Volume and so.Volume>0.5: print("  ",round(b.XMin,2),round(b.XMax,2),round(b.YMin,2),round(b.YMax,2),round(b.ZMin,2),round(b.ZMax,2))
