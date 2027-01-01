import cv2
import mediapipe as mp
import numpy as np
import math

class FaceService:
    def __init__(self):
        try:
            self.mp_face_mesh = mp.solutions.face_mesh
            self.face_mesh = self.mp_face_mesh.FaceMesh(
                static_image_mode=False,
                max_num_faces=2, # Increased to detect second person
                refine_landmarks=True, 
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
        except Exception as e:
            print(f"Error initializing MediaPipe: {e}")
            self.face_mesh = None
        
        # 3. Head Pose Estimation (3D Model Points for solvePnP)
        self.face_3d = np.array([
            [0.0, 0.0, 0.0],          # Nose tip
            [0.0, -330.0, -65.0],     # Chin
            [-225.0, 170.0, -135.0],  # Left eye left corner
            [225.0, 170.0, -135.0],   # Right eye right corner
            [-150.0, -150.0, -125.0], # Left Mouth corner
            [150.0, -150.0, -125.0]   # Right mouth corner
        ], dtype=np.float64)

    def analyze_video_file(self, file_path: str):
        if self.face_mesh is None:
            raise RuntimeError("Face analysis is unavailable on this server")
        cap = cv2.VideoCapture(file_path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        if not 1 <= fps <= 120:
            fps = 30
        frame_count = 0
        
        # Metrics storage
        blink_count = 0
        eye_closed = False
        
        gaze_scores = []
        head_stability_scores = []
        emotions_timeline = [] 
        
        # New Problem Detection Metircs
        blink_timestamps = []
        multiple_faces_detected = False
        looking_away_events = 0
        is_looking_away = False
        
        # Reading Detection (Eye Movement Variance)
        # We track horizontal eye position over time
        iris_x_history = [] 
        
        while cap.isOpened():
            success, image = cap.read()
            if not success:
                break
                
            frame_count += 1
            timestamp = frame_count / fps
            
            img_h, img_w, _ = image.shape
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            results = self.face_mesh.process(image_rgb)
            
            if results.multi_face_landmarks:
                # 1. Multiple Face Detection
                if len(results.multi_face_landmarks) > 1:
                    multiple_faces_detected = True
                
                # Analyze primary face (first one)
                face_landmarks = results.multi_face_landmarks[0]
                lm = face_landmarks.landmark
                
                # --- Head Pose ---
                # 2D Image Points
                face_2d = np.array([
                    (lm[1].x * img_w, lm[1].y * img_h),     # Nose
                    (lm[199].x * img_w, lm[199].y * img_h), # Chin
                    (lm[33].x * img_w, lm[33].y * img_h),   # Left Eye
                    (lm[263].x * img_w, lm[263].y * img_h), # Right Eye
                    (lm[61].x * img_w, lm[61].y * img_h),   # Left Mouth
                    (lm[291].x * img_w, lm[291].y * img_h)  # Right Mouth
                ], dtype=np.float64)
                
                # Camera Matrix
                focal_length = 1 * img_w
                cam_matrix = np.array([ [focal_length, 0, img_w / 2], [0, focal_length, img_h / 2], [0, 0, 1] ])
                dist_matrix = np.zeros((4, 1), dtype=np.float64)
                
                # Solve PnP
                success_pnp, rot_vec, trans_vec = cv2.solvePnP(self.face_3d * np.array([1, -1, -1]), face_2d, cam_matrix, dist_matrix)
                
                pitch, yaw = 0, 0
                if success_pnp:
                    rmat, _ = cv2.Rodrigues(rot_vec)
                    angles, _, _, _, _, _ = cv2.RQDecomp3x3(rmat)
                    pitch = angles[0] 
                    yaw = angles[1] 
                    
                    if -15 < pitch < 15 and -20 < yaw < 20:
                        head_stability_scores.append(100)
                    elif -30 < pitch < 30 and -40 < yaw < 40:
                        head_stability_scores.append(70)
                    else:
                        head_stability_scores.append(40)

                # --- Gaze & Looking Away ---
                # Check if looking away (Yaw > 20 deg)
                if abs(yaw) > 20 or abs(pitch) > 20:
                    if not is_looking_away:
                        looking_away_events += 1
                        is_looking_away = True
                    gaze_scores.append(40)
                else:
                    is_looking_away = False
                    gaze_scores.append(100)
                
                # Reading Detection Heuristic:
                # Track Iris Horizontal movement (Left/Right scan) relative to face center
                # Left Pupil: 468, Right Pupil: 473
                left_pupil = lm[468]
                iris_x_history.append(left_pupil.x)
                if len(iris_x_history) > fps * 2: iris_x_history.pop(0) # Keep last 2 sec

                # --- Blink Detection ---
                left_top = lm[159].y
                left_bot = lm[145].y
                eye_open_dist = abs(left_top - left_bot)
                
                if eye_open_dist < 0.012:
                    if not eye_closed:
                        blink_count += 1
                        blink_timestamps.append(timestamp)
                        eye_closed = True
                else:
                    eye_closed = False
                    
                # --- Emotion ---
                emotion = "Neutral"
                mouth_corners_width = np.sqrt((lm[61].x - lm[291].x)**2 + (lm[61].y - lm[291].y)**2)
                face_width = np.sqrt((lm[234].x - lm[454].x)**2) if (lm[234].x - lm[454].x) != 0 else 1
                smile_ratio = mouth_corners_width / face_width
                
                if smile_ratio > 0.50: emotion = "Happy"
                elif pitch > 15: emotion = "Thoughtful/Down"
                
                if frame_count % max(1, int(fps // 2)) == 0: 
                    emotions_timeline.append({"time": round(timestamp, 1), "label": emotion})

        cap.release()
        if not gaze_scores:
            raise ValueError("No face detected in the video")
        
        if frame_count == 0:
            return {"feedback": "Could not analyze video (0 frames).", "average_confidence": 0}

        # --- Aggregation & Output Metrics ---
        duration_sec = frame_count / fps
        avg_gaze = sum(gaze_scores) / len(gaze_scores) if gaze_scores else 0
        avg_body = sum(head_stability_scores) / len(head_stability_scores) if head_stability_scores else 0
        
        # Blink Rate
        blink_rate_per_min = (blink_count / duration_sec) * 60 if duration_sec > 0 else 0
        
        # Reading Analysis
        # Calculate variance of iris X position. High lateral variance with steady head = reading.
        iris_variance = np.var(iris_x_history) * 1000 if iris_x_history else 0
        is_reading = iris_variance > 0.5 and avg_body > 80 # Steady head but moving eyes
        
        # Stress Analysis (Fusion)
        stress_level = 20
        if blink_rate_per_min > 35: stress_level += 40
        elif blink_rate_per_min < 5: stress_level += 10
        if avg_body < 60: stress_level += 30
        if looking_away_events > 3: stress_level += 20
        
        stress_score = min(100, stress_level)
        
        # Final Confidence
        confidence_score = (avg_gaze * 0.40) + (avg_body * 0.30) + ((100-stress_score) * 0.30)
        
        # Flags
        issues = []
        if multiple_faces_detected: issues.append("Multiple people detected")
        if is_reading: issues.append("Possible reading from screen")
        if looking_away_events > 5: issues.append("Frequent looking away")
        
        feedback = self._generate_feedback(confidence_score, blink_rate_per_min, avg_body, stress_score, issues)
        
        return {
            "average_confidence": round(confidence_score, 1),
            "eye_contact_score": round(avg_gaze, 1),
            "body_language_score": round(avg_body, 1),
            "stress_index": round(stress_score, 1),
            "blink_rate_per_min": round(blink_rate_per_min, 1),
            "detection_issues": issues,
            "emotion_timeline": emotions_timeline[-8:],
            "feedback": feedback
        }

    def _generate_feedback(self, confidence, blink, body, stress, issues):
        parts = []
        
        # Critical Issues first
        if "Multiple people detected" in issues:
            parts.append("⚠ CRITICAL: Another person was detected in the frame.")
        if "Possible reading from screen" in issues:
            parts.append("⚠ Warning: It looks like you might be reading from notes. Try to speak naturally.")
            
        if confidence > 85: parts.append("Outstanding performance! You radiated confidence.")
        elif confidence > 65: parts.append("Good presentation. A bit more eye contact would help.")
        else: parts.append("You seem nervous. Try to look at the camera and relax.")
        
        if stress > 60: parts.append("High stress detected (rapid blinking or fidgeting). Take deep breaths.")
        
        if "Frequent looking away" in issues:
            parts.append("Try to maintain steady eye contact with the camera.")
            
        return " ".join(parts)
