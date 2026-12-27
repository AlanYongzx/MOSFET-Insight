"""Run from the project root. Only public manufacturer examples and synthetic lines."""
import pymupdf as pdf
import numpy as np
from trace312 import trace,_raster,_associate
from panels312 import panels
def crossing(curves,a,b):
    x,y=[np.array(curves[s]).T for s in (a,b)]
    span=np.linspace(max(x[0][0],y[0][0]),min(x[0][-1],y[0][-1]),200)
    d=np.interp(span,*x)-np.interp(span,*y)
    return d.max()>2 and d.min()<-2

def example():
    with pdf.open('reference/SCT015W120G3-4AG.pdf') as doc:
        seen=set()
        caps={'Ciss','Crss','Coss'}
        energies={'Eon','Eoff','Etot'}
        expected={'3':{f'VGS={v} V' for v in range(6,21,2)},'4':{f'VGS={v} V' for v in range(4,21,2)},'5':{'TJ=25 °C','TJ=200 °C'},'8':caps,'9':energies,'10':energies}
        for p in panels(doc):
            fig=str(p['fig'])
            if fig not in expected:continue
            pg=doc[p['p']-1];seen.add(fig)
            lines=trace(pg,p)
            curves={a['label']:a['xy'] for a in lines}
            print(fig,len(lines),list(curves))
            assert set(curves)==expected[fig] and len(curves)==len(lines)
            assert all(a['condition'] for a in lines)
            if fig in ('5','8','9','10'):
                pair={'5':('TJ=25 °C','TJ=200 °C'),'8':('Ciss','Coss')}.get(fig,('Eon','Eoff'))
                assert crossing(curves,*pair)
                # Same PDF rendered to pixels; PDF glyphs are still masked.
                tracks=_raster(pg,p['box'],p['kind'])
                names,_=_associate(pg,p,tracks)
                found={names[i][0]:np.c_[x,y] for i,(x,y,_) in enumerate(tracks) if i in names}
                assert crossing(found,*pair)
                for k,xy in found.items():
                    x,y=np.asarray(curves[k]).T
                    err=abs(np.interp(xy[:,0],x,y)-xy[:,1])
                    print(' raster vs vector (pt)',k,round(float(np.median(err)),3),round(float(np.percentile(err,95)),3))
                    assert np.percentile(err,95)<2
        assert seen==set(expected)

def synthetic():
    with pdf.open() as doc:
        pg=doc.new_page(width=220,height=220)
        p=dict(kind='energy_v',box=[10,10,210,210])
        for fn in (lambda x:200-.6*x,lambda x:150-.1*x):
            for x in range(20,200,5):pg.draw_line((x,fn(x)),(x+5,fn(x+5)),width=.6)
        curves=trace(pg,p)
        assert len(curves)==2 and crossing([c['xy'] for c in curves],0,1)
        pix=pg.get_pixmap(matrix=pdf.Matrix(4,4))
        flat=doc.new_page(width=220,height=220)
        flat.insert_image(flat.rect,pixmap=pix)
        curves=trace(flat,p)
        assert len(curves)==2 and crossing([c['xy'] for c in curves],0,1)
        print('synthetic vector fragments and flattened crossing passed')
if __name__=='__main__':synthetic();example()
