from flask import Flask, request, jsonify, send_from_directory
from uuid import uuid4
from PIL import Image, UnidentifiedImageError
from io import BytesIO
from flask_cors import CORS
import sqlite3, math, json
from pathlib import Path
from datetime import date

app = Flask(__name__)
CORS(app)
DB = Path(__file__).with_name('rentlink.db')
UPLOADS = Path(__file__).with_name('uploads')
UPLOADS.mkdir(exist_ok=True)
app.config['MAX_CONTENT_LENGTH'] = 6 * 1024 * 1024

@app.post('/api/upload')
def upload():
    f = request.files.get('image')
    if not f: return jsonify(error='Choose an image'), 400
    try:
        im = Image.open(f.stream)
        if im.format not in ('JPEG','PNG','WEBP') or im.width * im.height > 16000000:
            raise ValueError('Invalid image')
        im.load()
        name = uuid4().hex + '.jpg'
        im.convert('RGB').save(UPLOADS / name, 'JPEG', quality=85)
    except (ValueError, OSError, UnidentifiedImageError, Image.DecompressionBombError):
        return jsonify(error='Use a valid JPG, PNG or WebP image under 16 megapixels'), 400
    return jsonify(image='/api/uploads/' + name), 201

@app.get('/api/uploads/<path:name>')
def uploaded(name):
    return send_from_directory(UPLOADS, name)


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init():
    with db() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL, area TEXT, lat REAL, lon REAL, owner TEXT, description TEXT);
        CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, item_id INTEGER, customer TEXT, start TEXT, end TEXT, status TEXT DEFAULT 'Pending');''')
        if 'image' not in [r['name'] for r in c.execute('PRAGMA table_info(items)')]:
            c.execute("ALTER TABLE items ADD COLUMN image TEXT DEFAULT ''")
        if not c.execute('SELECT 1 FROM items LIMIT 1').fetchone():
            c.executemany('INSERT INTO items(name,category,price,area,lat,lon,owner,description) VALUES(?,?,?,?,?,?,?,?)', [
                ('DSLR Camera','Electronics',500,'Hyderabad',17.385,78.486,'Demo owner','Camera with kit lens'),
                ('Projector','Electronics',350,'Secunderabad',17.439,78.498,'Demo owner','Portable projector'),
                ('Cricket Kit','Sports',250,'Hyderabad',17.39,78.49,'Demo owner','Bat, ball and pads'),
                ('Camping Tent','Outdoors',400,'Hyderabad',17.40,78.50,'Demo owner','Four-person tent')])

        # Add the demo catalogue once, preserving existing listings and bookings.
        c.execute('CREATE TABLE IF NOT EXISTS app_meta (key TEXT PRIMARY KEY, value TEXT)')
        if not c.execute("SELECT 1 FROM app_meta WHERE key='catalog_v2'").fetchone():
            catalog=json.loads(Path(__file__).with_name('catalog.json').read_text())
            for i, item in enumerate(catalog):
                if item['slug']=='bicycle':
                    c.execute("UPDATE items SET category='Vehicles' WHERE name='Bicycle' AND owner='Demo owner'")
                existing=c.execute("SELECT id FROM items WHERE name=? AND owner='Demo owner'",(item['name'],)).fetchone()
                if existing:
                    c.execute("UPDATE items SET image=? WHERE id=? AND (image IS NULL OR image='')",('/illustrations/'+item['slug']+'.svg',existing['id']))
                else:
                    c.execute('INSERT INTO items(name,category,price,area,lat,lon,owner,description,image) VALUES(?,?,?,?,?,?,?,?,?)',
                        (item['name'],item['category'],item['price'],'Hyderabad',17.385+(i%6)*0.008,78.486+(i//6)*0.012,'Demo owner','Sample rental listing', '/illustrations/'+item['slug']+'.svg'))
            c.execute("INSERT INTO app_meta VALUES('catalog_v2','1')")

def distance(a,b,c,d):
    r=math.pi/180
    h=math.sin((c-a)*r/2)**2+math.cos(a*r)*math.cos(c*r)*math.sin((d-b)*r/2)**2
    return 6371*2*math.asin(min(1,math.sqrt(h)))

@app.get('/api/items')
def items():
    with db() as c: rows=[dict(x) for x in c.execute('SELECT * FROM items ORDER BY id DESC')]
    q=request.args.get('q','').lower(); cat=request.args.get('category','')
    rows=[x for x in rows if q in (x['name']+' '+x['description']+' '+x['area']).lower() and (not cat or x['category']==cat)]
    try:
        if 'lat' in request.args and 'lon' in request.args:
            a,b=float(request.args['lat']),float(request.args['lon'])
            if not (-90<=a<=90 and -180<=b<=180): raise ValueError()
            for x in rows: x['distance_km']=round(distance(a,b,x['lat'],x['lon']),2)
            rows.sort(key=lambda x:x['distance_km'])
    except ValueError: return jsonify(error='Invalid coordinates'),400
    return jsonify(rows)

@app.post('/api/items')
def add():
    d=request.get_json(silent=True) or {}
    try:
        name,cat,area,owner=[str(d[k]).strip() for k in ('name','category','area','owner')]
        price,lat,lon=float(d['price']),float(d['lat']),float(d['lon'])
        if not all((name,cat,area,owner)) or not (0<price<1e9 and -90<=lat<=90 and -180<=lon<=180): raise ValueError()
    except (KeyError,ValueError,TypeError): return jsonify(error='Enter valid item details and coordinates'),400
    with db() as c:
        image = str(d.get('image',''))
        if image and (not image.startswith('/api/uploads/') or not (UPLOADS / Path(image).name).is_file()): return jsonify(error='Invalid image'),400
        cur=c.execute('INSERT INTO items(name,category,price,area,lat,lon,owner,description,image) VALUES(?,?,?,?,?,?,?,?,?)',(name,cat,price,area,lat,lon,owner,str(d.get('description','')),image))
        return jsonify(id=cur.lastrowid),201

@app.post('/api/bookings')
def book():
    d=request.get_json(silent=True) or {}
    try:
        start,end=date.fromisoformat(d['start']),date.fromisoformat(d['end'])
        customer=d['customer'].strip(); item=int(d['item_id'])
        if start<date.today() or end<start or not customer: raise ValueError()
    except (KeyError,ValueError,TypeError,AttributeError): return jsonify(error='Enter a name and valid rental dates'),400
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        if not c.execute('SELECT 1 FROM items WHERE id=?',(item,)).fetchone(): return jsonify(error='Item not found'),404
        if c.execute("SELECT 1 FROM bookings WHERE item_id=? AND status IN ('Pending','Approved') AND start<=? AND end>=?",(item,end.isoformat(),start.isoformat())).fetchone(): return jsonify(error='Item already requested for these dates'),409
        cur=c.execute('INSERT INTO bookings(item_id,customer,start,end) VALUES(?,?,?,?)',(item,customer,start.isoformat(),end.isoformat()))
        return jsonify(id=cur.lastrowid,status='Pending'),201

@app.get('/api/bookings')
def bookings():
    with db() as c: return jsonify([dict(x) for x in c.execute('SELECT b.*, i.name, i.owner FROM bookings b JOIN items i ON i.id=b.item_id ORDER BY b.id DESC')])

@app.patch('/api/bookings/<int:id>')
def update(id):
    status=(request.get_json(silent=True) or {}).get('status')
    if status not in ('Approved','Rejected','Returned'): return jsonify(error='Invalid status'),400
    with db() as c:
        cur=c.execute("UPDATE bookings SET status=? WHERE id=? AND ((status='Pending' AND ? IN ('Approved','Rejected')) OR (status='Approved' AND ?='Returned'))",(status,id,status,status))
        if not cur.rowcount: return jsonify(error='Invalid booking or status transition'),400
    return jsonify(ok=True)

if __name__=='__main__':
    init()
    app.run(debug=False,port=5000)
