# Spectrum Sense

Spectrum Sense is a computer vision research project that explores whether head orientation in recorded interactions can provide a measurable behavior for researchers studying early signs associated with autism spectrum disorder (ASD). The project converts video frames into a summary of how often a person faces the camera or turns away.

This repository contains a Python desktop demo. Choose a local video to see the annotated preview, a color-coded breakdown of forward-facing and turned frames, and a count of frames where the app could not estimate head pose.

## How the desktop app works

1. **Detect a face.** MediaPipe locates faces in each readable frame. When several faces are visible, the app analyzes the largest detection.
2. **Locate facial landmarks.** A dlib model identifies 68 points around the eyes, nose, mouth, and jaw.
3. **Estimate head orientation.** OpenCV’s `solvePnP` matches selected 2D landmarks to a reference 3D face model. The app counts a frame as forward-facing when the estimated yaw, or side-to-side rotation, is within 15° of center.
4. **Summarize the video.** The dashboard reports the forward-facing percentage among frames with a pose estimate and shows how many frames could not be tracked.

## Original research experiment

The original experiment used dlib’s MMOD face detector and OpenCV’s `solvePnPRANSAC` to estimate head pose. It sampled approximately one frame per second and counted a frame as frontal when both yaw and pitch were within ±15°. A video triggered an experimental alert if more than half of the sampled frames were classified as non-frontal.

| Evaluation group | Correct classification reported in the original write-up |
| --- | ---: |
| Videos of children with confirmed ASD diagnoses | 93% |
| Videos of children reported to be without ASD, analyzed separately | 95% |

The report describes a 75-video test and a separate comparison analysis. It does not provide the comparison group size or a full confusion matrix. These figures describe the original experiment. The desktop demo displays head orientation and does not issue an ASD alert.

## Research scope

Head orientation tells us which way someone’s head is turned. Eye gaze would require a separate measurement. Spectrum Sense is a research and demonstration tool, and its output should not be used to screen for or diagnose ASD.

## Run locally

1. Install OpenCV, dlib, MediaPipe, NumPy, and Pygame in your Python environment.
2. Download and extract the [dlib facial landmark model](https://github.com/davisking/dlib-models/blob/master/shape_predictor_68_face_landmarks.dat.bz2). Save the extracted file as `models/shape_predictor_68_face_landmarks.dat`.
3. Keep `drawFace.py` and `reference_world.py` beside the main script. From the project folder, run:

   ```powershell
   python .\spectrum_sense2.py
   ```

4. Click **Choose video** and select a local video.
