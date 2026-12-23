from app import *
from collections import Counter
if __name__=='__main__':
 client=app.test_client()
 results={}
 for key,s in db().execute('select id,payload from docs').fetchall():
  d=json.loads(s)
  response=client.get('/thermal/'+key)
  assert response.status_code==200,d['name']
  results[d['name']]=dict(response.json,brand=d['brand'],id=key)
 Path('audit/model37.json').write_text(json.dumps(results),'utf8')
 print(Counter((s['brand'],bool(s['curve']),bool(s.get('fit'))) for s in results.values()))
