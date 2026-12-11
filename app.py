import os, sqlite3, uuid, secrets
from datetime import datetime, timezone
from flask import Flask, request, jsonify, render_template
app=Flask(__name__)
CATEGORIES=['Roads','Waste','Water','Infrastructure','Food','Education','Other']
STATUSES=['Open','In progress','Resolved']
DB=os.getenv('SQLITE_PATH','civicbridge.db')
connection=os.getenv('AZURE_STORAGE_CONNECTION_STRING')
table=None
if connection:
    from azure.data.tables import TableServiceClient
    table=TableServiceClient.from_connection_string(connection).create_table_if_not_exists('CivicReports')

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute('CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, title TEXT, description TEXT, category TEXT, area TEXT, latitude REAL, longitude REAL, status TEXT, created TEXT, volunteers INTEGER)')
    return c

def all_reports():
    if table:
        return sorted([{k:v for k,v in e.items() if k not in ('PartitionKey','RowKey')} for e in table.list_entities()],key=lambda r:r['created'],reverse=True)
    with db() as c: return [dict(r) for r in c.execute('SELECT * FROM reports ORDER BY created DESC')]

@app.get('/')
def home(): return render_template('index.html',categories=CATEGORIES)

@app.get('/api/reports')
def reports(): return jsonify(all_reports())

@app.post('/api/reports')
def create():
    d=request.get_json(silent=True) or {}
    if not isinstance(d,dict): return jsonify(error='Invalid request'),400
    r={}
    for k,limit in [('title',100),('description',1000),('area',120)]:
        v=d.get(k,''); v=v.strip() if isinstance(v,str) else ''
        if not v or len(v)>limit: return jsonify(error=f'Invalid {k} (maximum {limit} characters)'),400
        r[k]=v
    if d.get('category') not in CATEGORIES: return jsonify(error='Invalid category'),400
    r['category']=d['category']
    try:
        for k,limit in [('latitude',90),('longitude',180)]:
            v=d.get(k); r[k]=None if v in (None,'') else float(v)
            if r[k] is not None and not -limit<=r[k]<=limit: raise ValueError()
        if (r['latitude'] is None)!=(r['longitude'] is None): raise ValueError()
    except (ValueError,TypeError): return jsonify(error='Invalid coordinates'),400
    r.update(id=uuid.uuid4().hex,status='Open',created=datetime.now(timezone.utc).isoformat(),volunteers=0)
    if table: table.create_entity(dict(r,PartitionKey='reports',RowKey=r['id']))
    else:
        with db() as c: c.execute('INSERT INTO reports VALUES (:id,:title,:description,:category,:area,:latitude,:longitude,:status,:created,:volunteers)',r)
    return jsonify(r),201

@app.patch('/api/reports/<rid>')
def update(rid):
    key=os.getenv('ADMIN_KEY',''); supplied=request.headers.get('X-Admin-Key','')
    if not key or not secrets.compare_digest(key,supplied): return jsonify(error='Administrator authorization required'),403
    d=request.get_json(silent=True) or {}; status=d.get('status') if isinstance(d,dict) else None
    if status not in STATUSES: return jsonify(error='Invalid status'),400
    if not any(r['id']==rid for r in all_reports()): return jsonify(error='Not found'),404
    if table: table.update_entity({'PartitionKey':'reports','RowKey':rid,'status':status},mode='merge')
    else:
        with db() as c: c.execute('UPDATE reports SET status=? WHERE id=?',(status,rid))
    return jsonify(ok=True)

@app.post('/api/reports/<rid>/volunteer')
def volunteer(rid):
    # Anonymous expressions of interest, not verified volunteer identities.
    if table:
        from azure.core.exceptions import ResourceNotFoundError, ResourceModifiedError
        from azure.core import MatchConditions
        try:
            e=table.get_entity('reports',rid); e['volunteers']+=1
            table.update_entity(e,mode='merge',etag=e.metadata['etag'],match_condition=MatchConditions.IfNotModified)
        except ResourceNotFoundError: return jsonify(error='Not found'),404
        except ResourceModifiedError: return jsonify(error='Please retry'),409
    else:
        with db() as c:
            if not c.execute('UPDATE reports SET volunteers=volunteers+1 WHERE id=?',(rid,)).rowcount: return jsonify(error='Not found'),404
    return jsonify(ok=True)

@app.get('/health')
def health(): return jsonify(status='ok',storage='azure' if table else 'sqlite')
app.config['MAX_CONTENT_LENGTH']=16384
if __name__=='__main__': app.run(port=int(os.getenv('PORT','8000')))
