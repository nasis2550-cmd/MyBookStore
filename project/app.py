#!/usr/bin/env python3
import os
import json
from datetime import datetime
from math import radians, sin, cos, sqrt, atan2
from urllib.parse import unquote
from flask import Flask, jsonify, request, send_from_directory, abort

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, 'data')
BOOKSTORES_F = os.path.join(DATA_DIR, 'bookstores.json')
COMMENTS_F = os.path.join(DATA_DIR, 'comments.json')
INPUTS_F = os.path.join(DATA_DIR, 'inputs.json')

app = Flask(__name__, static_folder=HERE)

os.makedirs(DATA_DIR, exist_ok=True)

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return default
    return default

def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# in-memory caches
bookstores = load_json(BOOKSTORES_F, [])
comments = load_json(COMMENTS_F, [])
inputs = load_json(INPUTS_F, [])

@app.route('/')
def index():
    return send_from_directory(HERE, 'home.html')

@app.route('/home')
def home_page():
    return send_from_directory(HERE, 'home.html')

@app.route('/<path:filename>')
def static_files(filename):
    p = os.path.join(HERE, filename)
    if os.path.exists(p) and os.path.commonpath([HERE, p]) == HERE:
        return send_from_directory(HERE, filename)
    abort(404)

# -------- Stores CRUD --------
def _ensure_store_ids():
    global bookstores
    changed = False
    next_id = (max([s.get('id',0) for s in bookstores]) + 1) if bookstores else 1
    for s in bookstores:
        if s.get('id') is None:
            s['id'] = next_id
            next_id += 1
            changed = True
    if changed:
        save_json(BOOKSTORES_F, bookstores)
@app.route('/api/bookstores', methods=['GET', 'POST'])
def api_bookstores():
    if request.method == 'GET':
        _ensure_store_ids()
        return jsonify({'status':'success','count':len(bookstores),'data':bookstores})
    # create
    data = request.get_json() or {}
    # Relaxed validation: require only name; others optional
    if not (data.get('name') or '').strip():
        return jsonify({'status':'error','message':'name required'}), 400
    new_id = (max([s.get('id',0) for s in bookstores]) + 1) if bookstores else 1
    s = {
        'id': new_id,
        'name': (data.get('name') or '').strip(),
        'category': (data.get('category') or '').strip(),
        'books': (data.get('books') or '').strip(),
        'location': (data.get('location') or '').strip(),
        'address': (data.get('address') or '').strip(),
        'lat': data.get('lat'),
        'lng': data.get('lng'),
        'type': (data.get('type') or '').strip(),
        'phone': (data.get('phone') or '').strip(),
        'hours': (data.get('hours') or '').strip(),
        'rating': data.get('rating')
    }
    bookstores.append(s)
    save_json(BOOKSTORES_F, bookstores)
    return jsonify({'status':'success','data':s}), 201

@app.route('/api/bookstores/<int:store_id>', methods=['PUT','DELETE'])
def api_bookstore_item(store_id):
    # find store
    idx = next((i for i,s in enumerate(bookstores) if s.get('id')==store_id), None)
    if idx is None:
        return jsonify({'status':'error','message':'not found'}), 404
    if request.method == 'DELETE':
        removed = bookstores.pop(idx)
        save_json(BOOKSTORES_F, bookstores)
        return jsonify({'status':'success','data':removed})
    # update
    data = request.get_json() or {}
    target = bookstores[idx]
    for k in ['name','category','books','location','address','lat','lng','type','phone','hours','rating']:
        if k in data:
            target[k] = data[k]
    bookstores[idx] = target
    save_json(BOOKSTORES_F, bookstores)
    return jsonify({'status':'success','data':target})

# nearby using haversine
def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    return R * c

@app.route('/api/bookstores/nearby', methods=['GET'])
def api_nearby():
    lat = request.args.get('lat', type=float)
    lng = request.args.get('lng', type=float)
    radius_km = request.args.get('radius', default=10.0, type=float)
    if lat is None or lng is None:
        return jsonify({'status':'error','message':'lat,lng required'}), 400
    res = []
    for s in bookstores:
        try:
            slat = float(s.get('lat')) if s.get('lat') is not None else None
            slng = float(s.get('lng')) if s.get('lng') is not None else None
        except Exception:
            slat, slng = None, None
        if slat is None or slng is None:
            continue
        d = haversine_km(lat, lng, slat, slng)
        if d <= radius_km:
            s2 = dict(s)
            s2['distance_km'] = round(d,2)
            res.append(s2)
    res.sort(key=lambda x: x.get('distance_km', 9999))
    return jsonify({'status':'success','count':len(res),'data':res})

@app.route('/api/bookstores/<path:store_name>/dominant-type', methods=['GET'])
def api_dominant(store_name):
    name = unquote(store_name)
    s = next((x for x in bookstores if (x.get('name') or '').lower() == name.lower()), None)
    if not s:
        return jsonify({'status':'error','message':'not found'}), 404
    books = s.get('books','')
    types = [t.strip() for t in books.split(',') if t.strip()]
    dominant = types[0] if types else 'ทั่วไป'
    return jsonify({'status':'success','type':dominant,'all_types':types})

# -------- Comments --------
@app.route('/api/comments', methods=['GET','POST'])
def api_comments():
    global comments
    if request.method == 'GET':
        store = request.args.get('store') or request.args.get('store_name')
        if store:
            out = [c for c in comments if (c.get('store') or c.get('store_name')) == store]
            return jsonify({'status':'success','count':len(out),'data':out})
        return jsonify({'status':'success','count':len(comments),'data':comments})
    data = request.get_json(force=True) or {}
    text = (data.get('text') or '').strip()
    store = (data.get('store') or data.get('store_name') or '').strip()
    user = (data.get('user') or data.get('username') or 'ผู้ใช้').strip()
    if not store or not text:
        return jsonify({'status':'error','message':'missing store/text'}), 400
    entry = {
        'id': (max([c.get('id',0) for c in comments]) + 1) if comments else 1,
        'store': store,
        'text': text,
        'user': user,
        'ts': data.get('ts') or datetime.utcnow().isoformat()
    }
    comments.append(entry)
    save_json(COMMENTS_F, comments)
    # also log as input
    inputs.append({'type':'comment','store':store,'user':user,'value':text,'ts':entry['ts']})
    save_json(INPUTS_F, inputs)
    return jsonify({'status':'success','data':entry}), 201

@app.route('/api/comments/<int:comment_id>', methods=['DELETE'])
def api_comment_delete(comment_id):
    global comments
    idx = next((i for i,c in enumerate(comments) if c.get('id') == comment_id), None)
    if idx is None:
        return jsonify({'status':'error','message':'not found'}), 404
    removed = comments.pop(idx)
    save_json(COMMENTS_F, comments)
    # also log deletion as input event
    inputs.append({'type':'comment_delete','id':comment_id,'store':removed.get('store'),'user':removed.get('user'),'value':removed.get('text'),'ts': datetime.utcnow().isoformat()})
    save_json(INPUTS_F, inputs)
    return jsonify({'status':'success','data':removed})

# -------- Inputs logging --------
@app.route('/api/inputs', methods=['POST','GET'])
def api_inputs():
    global inputs
    if request.method == 'GET':
        return jsonify({'status':'success','count':len(inputs),'data':inputs})
    data = request.get_json(force=True) or {}
    entry = {
        'type': data.get('type') or 'input',
        'page': data.get('page') or request.headers.get('Referer','') or 'unknown',
        'value': data.get('value') or '',
        'user': data.get('user') or 'ผู้ใช้',
        'ts': datetime.utcnow().isoformat()
    }
    inputs.append(entry)
    save_json(INPUTS_F, inputs)
    return jsonify({'status':'success','data':entry}), 201

if __name__ == '__main__':
    # ensure files exist
    if not os.path.exists(BOOKSTORES_F):
        save_json(BOOKSTORES_F, [])
    if not os.path.exists(COMMENTS_F):
        save_json(COMMENTS_F, [])
    if not os.path.exists(INPUTS_F):
        save_json(INPUTS_F, [])
    print('Starting server at http://localhost:5000')
    app.run(host='0.0.0.0', port=5000, debug=True)
