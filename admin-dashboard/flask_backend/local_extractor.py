import re
import json

def extract_json_from_summary(text):
    print(f"Processing summary: {text}")  # Debug log
    try:
        # Try parsing as JSON
        return json.loads(text.strip())
    except json.JSONDecodeError:
        # Parse plain text format
        try:
            data = {}
            patterns = {
                "name": r"- name: ([^\n-]+)|name\s*[:=]\s*([^\n,]+)",
                "sleep_schedule": r"- sleep schedule: ([^\n-]+)|sleep schedule\s*[:=]\s*([^\n,]+)",
                "cleanliness": r"- cleanliness: ([^\n-]+)|cleanliness\s*[:=]\s*([^\n,]+)",
                "noise_tolerance": r"- noise tolerance: ([^\n-]+)|noise tolerance\s*[:=]\s*([^\n,]+)",
                "social_level": r"- social level: ([^\n-]+)|social level\s*[:=]\s*([^\n,]+)",
                "work_hours": r"- work hours: ([^\n-]+)|work hours\s*[:=]\s*([^\n,]+)"
            }
            for key, pattern in patterns.items():
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    value = (match.group(1) or match.group(2)).strip().rstrip('.').rstrip(',')
                    data[key] = value
                    print(f"Extracted {key}: {value}")  # Debug log
            if not data:
                print("No data extracted from summary")
                raise ValueError("No recognizable data found in summary.")
            required_fields = ["name", "sleep_schedule", "cleanliness", "noise_tolerance", "social_level", "work_hours"]
            missing_fields = [field for field in required_fields if field not in data]
            if missing_fields:
                print(f"Missing fields: {missing_fields}")
                raise ValueError(f"Missing required fields: {', '.join(missing_fields)}")
            print(f"Final extracted data: {data}")
            return data
        except Exception as e:
            print(f"Error parsing text: {str(e)}")
            raise ValueError(f"Failed to extract data: {str(e)}")
    except Exception as e:
        print(f"Error processing summary: {str(e)}")
        raise ValueError(f"Failed to extract JSON: {str(e)}")