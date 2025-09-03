# image_routes.py
from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename
import os, base64, time, json
import numpy as np
from models import db
from models.fitness_model import StudentImages
#import encodings_service  # <— your module
from helpers import encoding_service

image = Blueprint('image', __name__)

ALLOWED_DIR     = os.path.abspath(os.path.join('assets', 'Content'))
ENCODINGS_FILE  = os.path.abspath(os.path.join('assets', 'files', 'encodings.json'))

@image.route('/get_images', methods=['GET'])
def get_images():
    guid = request.args.get('reg_no')
    if not guid:
        return jsonify({'error': 'reg_no is required'}), 400

    rec = StudentImages.query.filter_by(student_id=guid).first()
    slots = [None]*4
    if rec:
        slots = [rec.img1, rec.img2, rec.img3, rec.img4]

    out = []
    for i, p in enumerate(slots, start=1):
        key = f'img{i}'
        if p:
            path = os.path.abspath(p)
            if path.startswith(ALLOWED_DIR) and os.path.exists(path):
                with open(path, 'rb') as f:
                    b64 = base64.b64encode(f.read()).decode()
                out.append({'image_key':key, 'success':True,  'image':b64})
                continue
        out.append({'image_key':key, 'success':False, 'image':None})
    return jsonify({'success':True, 'images':out})

@image.route('/save_images', methods=['POST'])
def save_images():
    guid = request.form.get('student_id')
    if not guid:
        return jsonify({'error': 'student_id is required'}), 400

    # 1) Ensure folders exist
    save_dir = os.path.join('assets','Content')
    os.makedirs(save_dir, exist_ok=True)

    # 2) Fetch existing DB record & delete all its files
    rec = StudentImages.query.filter_by(student_id=guid).first()
    if rec:
        for field in ['img1','img2','img3','img4']:
            path = getattr(rec, field)
            if path and path.startswith('./'):
                file_path = path[2:]  # remove leading ./
                if os.path.exists(file_path):
                    os.remove(file_path)

    # 3) Load + delete old encodings
    enc_dict = encoding_service.loadEncodings(ENCODINGS_FILE)
    encoding_service.deleteEncodings(guid, enc_dict)

    # 4) Save new uploads under 'files' (max 4)
    uploaded = []
    new_paths = {}
    files = request.files.getlist('files')
    for idx, file in enumerate(files[:4], start=1):
        filename = secure_filename(f"{guid}_{idx}.jpg")
        dest = os.path.join(save_dir, filename)
        file.save(dest)
        new_paths[f"img{idx}"] = f"./assets/Content/{filename}"
        uploaded.append(filename)

    # pad missing slots to None
    for idx in range(len(uploaded)+1, 5):
        new_paths[f"img{idx}"] = None

    # 5) Re-build encodings for just the newly saved files
    enc_dict = encoding_service.processAllImages(save_dir, uploaded, enc_dict)
    with open(ENCODINGS_FILE, 'w') as f:
        json.dump({
            k: [arr.tolist() for arr in v]
            for k, v in enc_dict.items()
        }, f)

    # 6) Upsert the DB record with new paths
    if rec:
        for idx in range(1, 5):
            setattr(rec, f"img{idx}", new_paths[f"img{idx}"])
    else:
        rec = StudentImages(student_id=guid, **new_paths)
        db.session.add(rec)

    db.session.commit()

    return jsonify({'message': 'Images and encodings updated'}), 200