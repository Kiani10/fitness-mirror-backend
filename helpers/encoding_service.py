# encodings_service.py
import os, json
import numpy as np
import face_recognition

def recordEncodings(path):
    img = face_recognition.load_image_file(path)
    encs = face_recognition.face_encodings(img)
    if not encs:
        print(f"No face found: {path}")
        return None
    print(f"Processed: {os.path.basename(path)}")
    return encs[0]

def deleteEncodings(guid, enc_dict):
    """ Remove the entire GUID entry """
    return enc_dict.pop(guid, None) is not None

def loadEncodings(file_path):
    if not os.path.exists(file_path) or os.path.getsize(file_path)==0:
        return {}
    with open(file_path,'r') as f:
        data = json.load(f)
    cleaned = {}
    for k,v in data.items():
        if isinstance(v,list) and all(isinstance(e,list) for e in v):
            cleaned[k] = [np.array(enc) for enc in v]
    return cleaned

def processAllImages(folder, filenames, existing_enc):
    encs = existing_enc.copy()
    groups = {}
    for fn in filenames:
        base = os.path.splitext(fn)[0]
        gid  = base.split('_')[0]
        groups.setdefault(gid, []).append(fn)

    for gid, files in groups.items():
        encs[gid] = []
        for fn in files:
            path = os.path.join(folder, fn)
            vec  = recordEncodings(path)
            if vec is not None:
                encs[gid].append(vec)
    return encs