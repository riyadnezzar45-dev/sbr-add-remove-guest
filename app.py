import os
import json
import time
import requests
from flask import Flask, request, jsonify
from byte import Encrypt_ID, encrypt_api

app = Flask(__name__)

USERS_FILE = "users.json"

def fetch_token(uid, password):
    url = f"https://jwt-drab.vercel.app/token?uid={uid}&password={password}"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            token = data.get("token", "").strip()
            print(f"[✓] Token fetched successfully for uid: {uid}")
            return token
    except Exception as e:
        print(f"[✗] Failed to fetch token: {e}")
    return None

def save_user(uid, target_id):
    try:
        with open(USERS_FILE, "r") as f:
            users = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        users = {}
    
    if str(uid) not in users:
        users[str(uid)] = []
    
    if str(target_id) not in users[str(uid)]:
        users[str(uid)].append(str(target_id))
    
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)
    return True

def remove_user_friend(target_id):
    try:
        with open(USERS_FILE, "r") as f:
            users = json.load(f)
        
        modified = False
        for uid in list(users.keys()):
            if str(target_id) in users[uid]:
                users[uid].remove(str(target_id))
                modified = True
                if not users[uid]:
                    del users[uid]
                    modified = True
        
        if modified:
            with open(USERS_FILE, "w") as f:
                json.dump(users, f, indent=2)
        return modified
    except Exception as e:
        print(f"[✗] Remove friend error: {e}")
        return False

def request_add_friend(player_id, jwt_token):
    if not jwt_token:
        return {"success": False, "error": "No token provided"}
    
    try:
        encrypted_id = Encrypt_ID(str(player_id))
        payload = f"08a7c4839f1e10{encrypted_id}1801"
        payload_bytes = bytes.fromhex(encrypt_api(payload))
        
        url = "https://clientbp.ggpolarbear.com/RequestAddingFriend"
        headers = {
            "Authorization": f"Bearer {jwt_token}",
            "X-Unity-Version": "2018.4.11f1",
            "X-GA": "v1 1",
            "ReleaseVersion": "OB53",
            "Content-Type": "application/x-www-form-urlencoded",
            "Content-Length": str(len(payload_bytes)),
            "User-Agent": "Dalvik/2.1.0 (Linux; Android 9)",
            "Connection": "close",
        }
        
        response = requests.post(url, headers=headers, data=payload_bytes, timeout=15)
        if response.status_code == 200:
            return {"success": True, "status_code": response.status_code}
        return {"success": False, "error": f"API Error: {response.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def remove_friend(player_id, jwt_token):
    if not jwt_token:
        return {"success": False, "error": "No token provided"}
    
    try:
        encrypted_id = Encrypt_ID(str(player_id))
        payload = f"08a7c4839f1e10{encrypted_id}1801"
        payload_bytes = bytes.fromhex(encrypt_api(payload))
        
        url = "https://clientbp.ggpolarbear.com/RemoveFriend"
        headers = {
            "Authorization": f"Bearer {jwt_token}",
            "X-Unity-Version": "2018.4.11f1",
            "X-GA": "v1 1",
            "ReleaseVersion": "OB53",
            "Content-Type": "application/x-www-form-urlencoded",
            "Content-Length": str(len(payload_bytes)),
            "User-Agent": "Dalvik/2.1.0 (Linux; Android 9)",
            "Connection": "close",
        }
        
        response = requests.post(url, headers=headers, data=payload_bytes, timeout=15)
        if response.status_code == 200:
            return {"success": True, "status_code": response.status_code}
        return {"success": False, "error": f"API Error: {response.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.route('/add', methods=['GET'])
def add_friend():
    uid = request.args.get('uid')
    password = request.args.get('pass')
    target_id = request.args.get('id')
    
    if not uid or not password or not target_id:
        return jsonify({
            "success": False,
            "error": "Missing parameters. Required: uid, pass, id",
            "example": "http://127.0.0.1:5000/add?uid=456721367&pass=BYGpl.....&id=1234"
        }), 400
    
    jwt_token = fetch_token(uid, password)
    
    if not jwt_token:
        return jsonify({
            "success": False,
            "error": "Failed to get authentication token. Check your uid and password."
        }), 401
    
    result = request_add_friend(target_id, jwt_token)
    
    if result["success"]:
        save_user(uid, target_id)
        return jsonify({
            "success": True,
            "message": "Friend request sent successfully",
            "data": {
                "added_by": uid,
                "target_id": target_id,
                "status": "pending_acceptance"
            }
        }), 200
    else:
        return jsonify({
            "success": False,
            "error": result.get("error", "Unknown error"),
            "target_id": target_id
        }), 500

@app.route('/remove', methods=['GET'])
def remove_friend_endpoint():
    uid = request.args.get('uid')
    password = request.args.get('pass')
    target_id = request.args.get('id')
    
    if not uid or not password or not target_id:
        return jsonify({
            "success": False,
            "error": "Missing parameters. Required: uid, pass, id",
            "example": "http://127.0.0.1:5000/remove?uid=456721367&pass=BYGpl.....&id=1234"
        }), 400
    
    jwt_token = fetch_token(uid, password)
    
    if not jwt_token:
        return jsonify({
            "success": False,
            "error": "Failed to get authentication token. Check your uid and password."
        }), 401
    
    result = remove_friend(target_id, jwt_token)
    
    if result["success"]:
        remove_user_friend(target_id)
        return jsonify({
            "success": True,
            "message": f"Friend {target_id} removed successfully",
            "data": {
                "removed_by": uid,
                "target_id": target_id
            }
        }), 200
    else:
        return jsonify({
            "success": False,
            "error": result.get("error", "Unknown error"),
            "target_id": target_id
        }), 500

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "online",
        "service": "Friend Management API",
        "server": "http://127.0.0.1:5000",
        "timestamp": time.time()
    }), 200

if __name__ == "__main__":
    print("=" * 60)
    print("")
    print(" Add Friend:")
    print("   http://127.0.0.1:5000/add?uid=1234&pass=fjxfuj&id=ID")
    print("")
    print("Remove Friend:")
    print("   http://127.0.0.1:5000/remove?uid=1234&pass=djdk&id=ID")
    print("=" * 60)
    
    app.run(host='127.0.0.1', port=5000, debug=False)