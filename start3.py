"""Launch from Windows or reuse the local V3 process."""
from urllib.request import urlopen
from urllib.error import URLError
import webbrowser
from threading import Timer

url='http://127.0.0.1:8312/'
try:
    with urlopen(url,timeout=2) as response:
        if b'/static/charts312.js' not in response.read():
            raise RuntimeError('8312 is occupied by a different service')
    webbrowser.open(url)
except URLError:
    from app import app,serve
    print('MOSFET Insight V3.12',url,'Ctrl+C to stop')
    Timer(1,webbrowser.open,args=[url]).start()
    serve(app,host='127.0.0.1',port=8312,threads=4,max_request_body_size=42*1024**2)

