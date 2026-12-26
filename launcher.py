"""Run the portable Windows release, or run this file directly from the source directory."""
from pathlib import Path
import os,sys,traceback,webbrowser,socket
def main():
    frozen=getattr(sys,'frozen',False)
    base=Path(sys.executable if frozen else __file__).resolve().parent
    os.chdir(base)
    os.environ.setdefault('MOS_DATA',str(base/'data310'))
    from app import app,ingest,root
    from waitress import create_server
    flag=root/'.initialized'
    if not flag.exists():
        print('首次运行，正在导入示例手册…',flush=True)
        for file in sorted((base/'datasheets').glob('*.pdf')):
            print(file.name,flush=True)
            ingest(file.read_bytes(),file.name)
        flag.write_text('v3.10',encoding='utf8')
    for port in range(8322,8342):
        sock=socket.socket()
        try:
            if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
                sock.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            sock.bind(('127.0.0.1',port))
            sock.listen(128)
            break
        except OSError:
            sock.close()
            continue
    else:
        raise RuntimeError('本地端口 8322–8341 均被占用')
    server=create_server(app,sockets=[sock],threads=4,max_request_body_size=42*1024**2)
    url=f'http://127.0.0.1:{port}/'
    print('MOSFET Insight V3.10   '+url,flush=True)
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
