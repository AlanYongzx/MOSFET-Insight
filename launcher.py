"""Run the portable Windows release, or run this file directly from the source directory."""
from pathlib import Path
import os,sys,traceback,webbrowser
def main():
    frozen=getattr(sys,'frozen',False)
    base=Path(sys.executable if frozen else __file__).resolve().parent
    os.chdir(base)
    os.environ['MOS_DATA']=str(base/'data')
    from app import app,ingest,root
    from waitress import create_server
    flag=root/'.initialized'
    if not flag.exists():
        print('首次运行，正在导入示例手册…',flush=True)
        for file in sorted((base/'datasheets').glob('*.pdf')):
            print(file.name,flush=True)
            ingest(file.read_bytes())
        flag.write_text('v1.2',encoding='utf8')
    for port in range(18120,18140):
        try:
            server=create_server(app,host='127.0.0.1',port=port,threads=4,max_request_body_size=42*1024**2)
            break
        except OSError:
            continue
    else:
        raise RuntimeError('本地端口 18120–18139 均被占用')
    url=f'http://127.0.0.1:{port}/'
    print('MOSFET Insight V1.2   '+url,flush=True)
    print('请保留此窗口。关闭窗口或按 Ctrl+C 停止本地服务。',flush=True)
    if '--quiet' not in sys.argv:
        webbrowser.open(url)
    server.run()
if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:pass
    except Exception:
        traceback.print_exc()
        if '--quiet' not in sys.argv:input('启动失败，按回车退出。')
        sys.exit(1)
