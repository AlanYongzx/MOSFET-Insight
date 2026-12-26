"""Additional measured axes are kept separate from engineering models."""
import io,csv,math,xlsxwriter
from flask import send_file
EXTRA={'ID–VDS|A':'VDS','ID–VGS|A':'VGS','Custom|custom':None}
def metadata(cfg):
    name=EXTRA[cfg['kind']]
    if name:
        return dict(xname=name,xunit='V',yname='ID',unit='A',title=cfg['kind'].split('|')[0])
    labels={}
    for key in ('title','xname','xunit','yname','unit'):
        v=cfg['labels'].get(key)
        if not isinstance(v,str) or not 1<=len(v.strip())<=60 or not v.isprintable():
            raise ValueError('请填写曲线名称、两个轴名和单位，无量纲可填 1')
        labels[key]=v.strip()
    return labels

def validate(cfg):
    a,z,m,n=map(float,cfg['axes'])
    if not (-1e30<=a<z<=1e30 and -1e30<=m<n<=1e30 and cfg['logs'] in ('','x','y','xy')
            and ('x' not in cfg['logs'] or a>0) and ('y' not in cfg['logs'] or m>0)):
        raise ValueError('请检查坐标范围和对数轴')
    return metadata(cfg)

def export(name,r,fmt):
    rows=[[r['xname']+' / '+r['xunit'],r['yname']+' / '+r['unit'],'型号','曲线','页码','条件','方法','对数轴','X起点','X终点','Y起点','Y终点']]
    rows.extend([[x,y,name,r['title'],r['p'],r['note'],r['method'],r['logs'] or '无',*r['axes']] for x,y in r['points']])
    if fmt=='csv':
        buf=io.StringIO(newline='')
        out=csv.writer(buf)
        for row in rows:
            out.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v for v in row])
        data=buf.getvalue().encode('utf-8-sig')
    else:
        buf=io.BytesIO()
        with xlsxwriter.Workbook(buf,{'strings_to_formulas':False,'strings_to_urls':False}) as wb:
            ws=wb.add_worksheet('标定数据')
            hdr=wb.add_format(dict(bg_color='#104541',font_color='white',bold=True))
            ws.set_column(0,11,20);ws.set_column(5,5,45)
            for i,row in enumerate(rows):ws.write_row(i,0,row,None if i else hdr)
            ws.freeze_panes(1,2);ws.autofilter(0,0,len(rows)-1,len(rows[0])-1)
        data=buf.getvalue()
    return send_file(io.BytesIO(data),as_attachment=True,download_name=name+'-'+r['k']+'-'+str(r['custom'])+'.'+fmt)
