from flask import Flask, request, jsonify, make_response, send_from_directory
from flask_cors import CORS
from db_config import get_connection
from local_extractor import extract_json_from_summary
import bcrypt
import mysql.connector
import re
import json
import os
from datetime import datetime

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "http://localhost:3000"}}, supports_credentials=True)

# Configure upload folder
UPLOAD_FOLDER = 'uploads/profile_pics'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def calculate_match_score(new_user, existing_user):
    score = 0
    explanation = []

    if new_user["sleep_schedule"] == existing_user["sleep_schedule"]:
        score += 30
        explanation.append("same sleep schedule")

    if new_user["cleanliness"] == existing_user["cleanliness"]:
        score += 25
        explanation.append("similar cleanliness")

    if new_user["noise_tolerance"] == existing_user["noise_tolerance"]:
        score += 15
        explanation.append("similar noise tolerance")

    if new_user["social_level"] == existing_user["social_level"]:
        score += 20
        explanation.append("similar social habits")

    if new_user["work_hours"] == existing_user["work_hours"]:
        score += 10
        explanation.append("same work hours")

    return score, ", ".join(explanation)

# Add CORS headers to all responses
@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
    response.headers['Access-Control-Allow-Credentials'] = 'true'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, Accept'
    return response

@app.route("/")
def home():
    return "Roommate AI backend running (local parser)"

@app.route('/uploads/profile_pics/<filename>')
def serve_profile_picture(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/signup', methods=['POST'])
def signup():
    try:
        data = request.get_json()
        print("✅ Received signup data:", data)

        name = data.get("name")
        email = data.get("email")
        password = data.get("password")

        if not name or not email or not password:
            return jsonify({"error": "Missing fields"}), 400

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM user_accounts WHERE email = %s", (email,))
        if cursor.fetchone():
            return jsonify({"error": "User already exists"}), 409

        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

        cursor.execute("""
            INSERT INTO user_accounts (name, email, password_hash)
            VALUES (%s, %s, %s)
        """, (name, email, hashed_password))
        conn.commit()

        return jsonify({"message": "Signup successful"}), 201

    except Exception as e:
        print("❌ Exception:", e)
        return jsonify({"error": str(e)}), 500

    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        print("✅ Received login data:", data)

        email = data.get("email")
        password = data.get("password")

        if not email or not password:
            return jsonify({"error": "Missing email or password"}), 400

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        # Check if admin
        cursor.execute("SELECT * FROM admin_users WHERE username = %s", (email,))
        admin_user = cursor.fetchone()

        if admin_user:
            try:
                if bcrypt.checkpw(password.encode('utf-8'), admin_user["password_hash"].encode('utf-8')):
                    return jsonify({
                        "message": "Login successful",
                        "isAdmin": True,
                        "email": admin_user["username"],
                        "name": "Admin",
                        "first_time": admin_user["last_login"] is None
                    }), 200
                else:
                    return jsonify({"error": "Invalid password"}), 401
            except (ValueError, TypeError):
                if admin_user["password_hash"] == password:
                    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    cursor.execute("UPDATE admin_users SET last_login = %s WHERE username = %s", (current_time, email))
                    conn.commit()
                    return jsonify({
                        "message": "Login successful",
                        "isAdmin": True,
                        "email": admin_user["username"],
                        "name": "Admin",
                        "first_time": admin_user["last_login"] is None
                    }), 200
                else:
                    return jsonify({"error": "Invalid password"}), 401

        # Check if regular user
        cursor.execute("SELECT * FROM user_accounts WHERE email = %s", (email,))
        user = cursor.fetchone()

        if not user:
            return jsonify({"error": "User not found"}), 404

        try:
            if bcrypt.checkpw(password.encode('utf-8'), user["password_hash"].encode('utf-8')):
                first_time = user["last_login"] is None
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                cursor.execute("UPDATE user_accounts SET last_login = %s WHERE email = %s", (current_time, email))
                conn.commit()
                return jsonify({
                    "message": "Login successful",
                    "isAdmin": False,
                    "email": user["email"],
                    "name": user["name"],
                    "first_time": first_time
                }), 200
            else:
                return jsonify({"error": "Invalid password"}), 401
        except (ValueError, TypeError):
            if user["password_hash"] == password:
                first_time = user["last_login"] is None
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                cursor.execute("UPDATE user_accounts SET last_login = %s WHERE email = %s", (current_time, email))
                conn.commit()
                return jsonify({
                    "message": "Login successful",
                    "isAdmin": False,
                    "email": user["email"],
                    "name": user["name"],
                    "first_time": first_time
                }), 200
            else:
                return jsonify({"error": "Invalid password"}), 401

    except Exception as e:
        print("❌ Exception in login:", type(e).__name__, str(e))
        return jsonify({"error": str(e)}), 500

    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/fetch-user-profile', methods=['GET'])
def fetch_user_profile():
    try:
        email = request.args.get('email')
        if not email:
            return jsonify({"error": "Email is required"}), 400

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT up.description, up.profile_picture 
            FROM user_profiles up
            JOIN user_accounts ua ON up.name = ua.name
            WHERE ua.email = %s
        """, (email,))
        profile = cursor.fetchone()

        if not profile:
            return jsonify({"error": "Profile not found"}), 404

        return jsonify({
            "description": profile["description"] or "I am a night owl who loves a clean space!",
            "profile_picture": profile["profile_picture"] or "https://via.placeholder.com/50"
        }), 200

    except Exception as e:
        print("❌ Exception:", e)
        return jsonify({"error": str(e)}), 500

    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/update-profile', methods=['POST', 'OPTIONS'])
def update_profile():
    if request.method == 'OPTIONS':
        response = make_response()
        response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, Accept'
        return response

    try:
        email = request.form.get('email')
        description = request.form.get('description')
        file = request.files.get('profile_picture')

        if not email:
            response = make_response(jsonify({"error": "Email is required"}), 400)
            response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
            response.headers['Access-Control-Allow-Credentials'] = 'true'
            return response

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        # Fetch user profile ID based on email
        cursor.execute("""
            SELECT up.id 
            FROM user_profiles up
            JOIN user_accounts ua ON up.name = ua.name
            WHERE ua.email = %s
        """, (email,))
        user = cursor.fetchone()

        if not user:
            response = make_response(jsonify({"error": "User not found"}), 404)
            response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
            response.headers['Access-Control-Allow-Credentials'] = 'true'
            return response

        user_id = user['id']
        update_data = {}
        update_query_parts = []
        update_values = []

        # Handle description update
        if description:
            update_data['description'] = description
            update_query_parts.append("description = %s")
            update_values.append(description)

        # Handle profile picture upload
        profile_picture_path = None
        if file and allowed_file(file.filename):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{email}_{timestamp}.{file.filename.rsplit('.', 1)[1].lower()}"
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            profile_picture_path = f"/uploads/profile_pics/{filename}"
            update_data['profile_picture'] = profile_picture_path
            update_query_parts.append("profile_picture = %s")
            update_values.append(profile_picture_path)

        if not update_query_parts:
            response = make_response(jsonify({"error": "No valid data provided to update"}), 400)
            response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
            response.headers['Access-Control-Allow-Credentials'] = 'true'
            return response

        # Update user_profiles table
        update_query = f"""
            UPDATE user_profiles 
            SET {', '.join(update_query_parts)}
            WHERE id = %s
        """
        update_values.append(user_id)
        cursor.execute(update_query, update_values)
        conn.commit()

        response = make_response(jsonify({
            "message": "Profile updated successfully",
            "description": description,
            "profile_picture": profile_picture_path
        }), 200)
        response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        return response

    except Exception as e:
        print("❌ Exception in update_profile:", type(e).__name__, str(e))
        response = make_response(jsonify({"error": str(e)}), 500)
        response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        return response

    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/fetch-match-results', methods=['GET'])
def fetch_match_results():
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT mr.id, up1.name AS student_name, up2.name AS partner_name, 
                   mr.room_number, mr.score AS match_score
            FROM match_results mr
            JOIN user_profiles up1 ON mr.user_id = up1.id
            JOIN user_profiles up2 ON mr.matched_with_id = up2.id
        """)
        results = cursor.fetchall()

        return jsonify(results), 200

    except Exception as e:
        print("❌ Exception:", e)
        return jsonify({"error": str(e)}), 500

    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/fetch-stats', methods=['GET'])
def fetch_stats():
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) AS total_rooms FROM room_data")
        total_rooms = cursor.fetchone()['total_rooms']

        cursor.execute("SELECT COUNT(*) AS available_rooms FROM room_data WHERE available = TRUE")
        available_rooms = cursor.fetchone()['available_rooms']

        cursor.execute("SELECT COUNT(DISTINCT user_id) AS students_allotted FROM match_results")
        students_allotted = cursor.fetchone()['students_allotted']

        return jsonify({
            "total_rooms": total_rooms,
            "available_rooms": available_rooms,
            "students_allotted": students_allotted
        }), 200

    except Exception as e:
        print("❌ Exception:", e)
        return jsonify({"error": str(e)}), 500

    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/logout', methods=['POST'])
def logout():
    return jsonify({"message": "Logout successful"}), 200

@app.route('/extract-summary', methods=['POST'])
def extract_summary():
    try:
        data = request.get_json()
        print("Received data:", data)
        summary = data.get('summary')
        if not summary:
            print("No summary provided")
            return jsonify({"success": False, "error": "No summary provided"}), 400
        try:
            extracted = extract_json_from_summary(summary)
            if not extracted:
                print("Extraction failed: Empty or invalid summary")
                return jsonify({"success": False, "error": "Failed to extract JSON: Empty or invalid summary"}), 400
            print("Extracted data:", extracted)
            return jsonify({"success": True, "data": extracted})
        except ValueError as ve:
            print("ValueError:", str(ve))
            return jsonify({"success": False, "error": f"Failed to extract JSON: {str(ve)}"}), 400
        except Exception as e:
            print("Unexpected error:", str(e))
            return jsonify({"success": False, "error": f"Error processing summary: {str(e)}"}), 500
    except Exception as e:
        print("Invalid request:", str(e))
        return jsonify({"success": False, "error": f"Invalid request: {str(e)}"}), 400

@app.route('/submit-profile', methods=['POST'])
def submit_profile():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400

        voice_summary = data.get('voiceSummary', '')
        window_preference = data.get('windowPreference', 'no')
        floor_preference = data.get('floorPreference', '1st')

        extracted = {}
        if voice_summary:
            try:
                extracted = extract_json_from_summary(voice_summary)
                if not extracted:
                    print("Extraction failed: Empty or invalid summary, falling back to JSON/regex")
            except ValueError as ve:
                print(f"ValueError in extract_json_from_summary: {ve}")
                extracted = {}
            except Exception as e:
                print(f"Unexpected error in extract_json_from_summary: {e}")
                response = make_response(jsonify({"error": f"Error processing voice summary: {str(e)}"}), 500)
                response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
                response.headers['Access-Control-Allow-Credentials'] = 'true'
                return response
        else:
            print("No voice summary provided, falling back to JSON/regex")

        if not extracted:
            try:
                json_match = re.search(r'{[\s\S]*}', voice_summary)
                if json_match:
                    parsed = json.loads(json_match[0])
                    extracted = {
                        "name": parsed.get("name", "").strip(),
                        "sleep_schedule": parsed.get("sleep_schedule", "").strip().lower().replace("night owl", "night_owl").replace("early bird", "early_bird"),
                        "cleanliness": parsed.get("cleanliness", "").strip().lower(),
                        "noise_tolerance": parsed.get("noise_tolerance", "").strip().lower(),
                        "social_level": parsed.get("social_level", "").strip().lower(),
                        "work_hours": parsed.get("work_hours", "").strip().lower().replace("late at night", "night")
                    }
                    print("JSON extracted fields:", extracted)
            except (json.JSONDecodeError, ValueError) as e:
                print(f"JSON parsing failed: {e}")

        if not extracted or not all(extracted.values()):
            patterns = {
                "name": r"(?:name\s*[:=]\s*)(.+?)(?=\s*-|\s*$)",
                "sleep_schedule": r"(?:sleep\s*schedule\s*[:=]\s*)(.+?)(?=\s*-|\s*$)",
                "cleanliness": r"(?:cleanliness\s*[:=]\s*)(.+?)(?=\s*-|\s*$)",
                "noise_tolerance": r"(?:noise\s*tolerance\s*[:=]\s*)(.+?)(?=\s*-|\s*$)",
                "social_level": r"(?:social\s*level\s*[:=]\s*)(.+?)(?=\s*-|\s*$)",
                "work_hours": r"(?:work\s*hours\s*[:=]\s*)(.+?)(?=\s*-|\s*$)"
            }
            for field, pattern in patterns.items():
                match = re.search(pattern, voice_summary, re.IGNORECASE)
                if match:
                    extracted[field] = match.group(1).strip().lower().replace("night owl", "night_owl").replace("early bird", "early_bird").replace("late at night", "night")
                    print(f"Extracted {field}: {extracted[field]}")

        valid_values = {
            "sleep_schedule": ["night_owl", "early_bird"],
            "cleanliness": ["high", "moderate", "low"],
            "noise_tolerance": ["high", "moderate", "low"],
            "social_level": ["introvert", "moderate", "extrovert"],
            "work_hours": ["morning", "evening", "night"]
        }
        required_fields = ["name", "sleep_schedule", "cleanliness", "noise_tolerance", "social_level", "work_hours"]
        missing_fields = [field for field in required_fields if field not in extracted or not extracted[field]]
        if missing_fields:
            print(f"Missing fields: {missing_fields}")
            response = make_response(jsonify({"error": f"Missing required fields: {', '.join(missing_fields)}"}), 400)
            response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
            response.headers['Access-Control-Allow-Credentials'] = 'true'
            return response

        invalid_fields = []
        for field in required_fields:
            if field not in extracted or not extracted[field]:
                extracted[field] = "Unknown User" if field == 'name' else "unspecified"
                invalid_fields.append(f"{field}: missing or empty, defaulted to {'Unknown User' if field == 'name' else 'unspecified'}")
            elif field != "name" and extracted[field].lower() not in valid_values[field]:
                invalid_fields.append(f"{field}: must be one of {', '.join(valid_values[field])} (got: {extracted[field]})")
                extracted[field] = "unspecified"

        if invalid_fields:
            print(f"Invalid fields: {invalid_fields}")
            response = make_response(jsonify({"error": f"Invalid values in voice summary: {'; '.join(invalid_fields)}"}), 400)
            response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
            response.headers['Access-Control-Allow-Credentials'] = 'true'
            return response

        floor_map = {"1st": 1, "2nd": 2, "3rd": 3}
        floor_preference_int = floor_map.get(floor_preference.lower(), 1)
        near_window_preference = window_preference.lower() == 'yes'

        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)

            insert_user = """
            INSERT INTO user_profiles 
            (name, sleep_schedule, cleanliness, noise_tolerance, social_level, work_hours, near_window_preference, floor_preference)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            user_values = (
                extracted["name"],
                extracted["sleep_schedule"],
                extracted["cleanliness"],
                extracted["noise_tolerance"],
                extracted["social_level"],
                extracted["work_hours"],
                near_window_preference,
                floor_preference_int
            )

            cursor.execute(insert_user, user_values)
            new_user_id = cursor.lastrowid
            conn.commit()

            cursor.execute("SELECT * FROM user_profiles WHERE id != %s", (new_user_id,))
            existing_users = cursor.fetchall()

            best_score = -1
            best_match = None
            reason = ""

            for user in existing_users:
                score, explanation = calculate_match_score(extracted, user)
                if score > best_score:
                    best_score = score
                    best_match = user
                    reason = explanation

            cursor.execute("""
                SELECT * FROM room_data
                WHERE available = TRUE AND UPPER(type) = 'TWIN'
                AND window_side = %s
                AND floor = %s
                LIMIT 1
            """, (near_window_preference, floor_preference_int))
            room = cursor.fetchone()

            if not room:
                cursor.execute("""
                    SELECT * FROM room_data
                    WHERE available = TRUE AND UPPER(type) = 'TWIN'
                    LIMIT 1
                """)
                room = cursor.fetchone()

            assigned_room = room["room_number"] if room else "N/A"

            if best_match:
                cursor.execute("""
                    INSERT INTO match_results (user_id, matched_with_id, room_number, score, reason)
                    VALUES (%s, %s, %s, %s, %s)
                """, (new_user_id, best_match["id"], assigned_room, best_score, reason))

            if room:
                cursor.execute("UPDATE room_data SET available = FALSE WHERE room_id = %s", (room["room_id"],))

            conn.commit()

            response = make_response(jsonify({
                "matchedWith": best_match["name"] if best_match and "name" in best_match else "No match",
                "score": f"{best_score}%",
                "reason": reason,
                "assigned_room": assigned_room
            }))
            response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
            response.headers['Access-Control-Allow-Credentials'] = 'true'
            return response

        except mysql.connector.Error as db_error:
            print(f"Database error: {db_error}")
            response = make_response(jsonify({"error": f"Database error: {str(db_error)}"}), 500)
            response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
            response.headers['Access-Control-Allow-Credentials'] = 'true'
            return response
        finally:
            if conn and conn.is_connected():
                cursor.close()
                conn.close()

    except Exception as e:
        print(f"Unexpected error: {e}")
        response = make_response(jsonify({"error": f"Unexpected error: {str(e)}"}), 500)
        response.headers['Access-Control-Allow-Origin'] = 'http://localhost:3000'
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        return response

if __name__ == "__main__":
    app.run(debug=True, port=5000)
