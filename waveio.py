import csv, io
import numpy as np

def read_wave(file):
    if file.filename.lower().endswith('.mat'):
        from scipy.io import loadmat
        data=loadmat(file.stream,squeeze_me=True)
        cols={}
        for name,a in data.items():
            if not isinstance(a,np.ndarray) or a.dtype.kind not in 'fiu':continue
            if a.ndim==1:cols[name]=a
            elif a.ndim==2 and min(a.shape)<=32:
                for j,v in enumerate(a.T if a.shape[0]>=a.shape[1] else a):
                    cols[f'{name}[{j+1}]']=v
        if not cols:raise ValueError('需要 MAT v4–7.2 实数向量或矩阵')
        names=list(cols)
        vectors=list(cols.values())
    else:
        text=file.read().decode('utf-8-sig')
        lines=text.strip().splitlines()
        delim=max(',;\t',key=lines[0].count)
        reader=csv.reader(lines,delimiter=delim)
        names=[s.strip() for s in next(reader)]
        def number(s):
            return float(s.replace(',','.') if delim!=',' else s)
        try:
            list(map(number,names))
        except ValueError:pass
        else:
            reader=csv.reader(lines,delimiter=delim)
            names=[f'列 {i+1}' for i in range(len(names))]
        rows=[]
        for i,row in enumerate(reader):
            if not row:continue
            if len(row)!=len(names):raise ValueError(f'数据行 {i+1} 列数不一致')
            try:rows.append(list(map(number,row)))
            except ValueError:raise ValueError(f'数据行 {i+1} 含非数字')
            if len(rows)*len(names)>3000000:raise ValueError('请分段导出，最多 300 万个数值')
        vectors=list(np.asarray(rows).T)
    if len(vectors)<2 or sum(map(len,vectors))>3000000 or any(not np.isfinite(v).all() for v in vectors):
        raise ValueError('需要至少两列有限数据，最多 300 万个数值')
    return dict(names=names,columns=[v.tolist() for v in vectors])
