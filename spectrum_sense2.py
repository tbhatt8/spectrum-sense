#!/usr/bin/env python3
"""Preview a local video and summarize estimated head direction."""
import argparse
from pathlib import Path
import tkinter as tk
from tkinter import filedialog

BASE_DIR = Path(__file__).resolve().parent
PREDICTOR_PATH = BASE_DIR / "models" / "shape_predictor_68_face_landmarks.dat"


def choose_video():
    root = tk.Tk()
    root.withdraw()
    try:
        return filedialog.askopenfilename(title="Select a video")
    finally:
        root.destroy()


class Dashboard:
    """Draw the preview and frame statistics in a single Pygame window."""

    PLUM = (115, 75, 94)
    SILVER = (188, 189, 192)
    CHARCOAL = (86, 88, 87)
    SLATE = (138, 141, 145)
    PEACH = (245, 211, 200)
    PAPER = (249, 245, 244)
    WHITE = (255, 255, 255)
    INK = (45, 39, 43)
    VIDEO = (47, 39, 47)

    def __init__(self, pygame):
        self.pg = pygame
        self.screen = pygame.display.set_mode((900, 620))
        pygame.display.set_caption("Spectrum Sense")
        self.viewport = pygame.Rect(32, 114, 516, 370)
        self.button = pygame.Rect(32, 537, 197, 49)
        self.keyboard_focus = False
        self.hover = 0.0
        self.hand_cursor = False
        family = pygame.font.match_font("segoeui,inter,aptos,dejavusans")
        heading = pygame.font.match_font("segoeui,inter,aptos,dejavusans", bold=True)
        self.fonts = {
            "title": pygame.font.Font(heading, 34),
            "metric": pygame.font.Font(heading, 46),
            "heading": pygame.font.Font(heading, 22),
            "button": pygame.font.Font(heading, 16),
            "body": pygame.font.Font(family, 16),
            "small": pygame.font.Font(family, 14),
        }

    def text(self, value, font, color, position, anchor="topleft"):
        label = self.fonts[font].render(value, True, color)
        self.screen.blit(label, label.get_rect(**{anchor: position}))

    def round_rect(self, rect, color, radius=16, width=0):
        self.pg.draw.rect(self.screen, color, rect, width, border_radius=radius)

    def draw(self, preview, processed, forward, untracked, state, dt):
        pg = self.pg
        self.screen.fill(self.PAPER)
        self.round_rect((32, 33, 7, 52), self.PLUM, 4)
        self.text("Spectrum Sense", "title", self.INK, (51, 26))
        self.text("Video preview", "small", self.CHARCOAL, (548, 87), "topright")

        self.round_rect(self.viewport, self.VIDEO, 20)
        if preview is None:
            center_x = self.viewport.centerx
            self.round_rect((center_x - 29, 221, 58, 52), self.PLUM, 14)
            pg.draw.polygon(self.screen, self.PEACH,
                            [(center_x - 5, 236), (center_x - 5, 258), (center_x + 12, 247)])
            self.text("Select a video to get started", "heading", self.WHITE,
                      (center_x, 302), "center")
            self.text("Choose a file from your computer.", "body", self.SILVER,
                      (center_x, 335), "center")
        else:
            self.screen.blit(preview, preview.get_rect(center=self.viewport.center))

        tracked = processed - untracked
        turned = tracked - forward
        share = forward / tracked if tracked else None
        self.round_rect((568, 114, 300, 370), self.WHITE, 20)
        self.round_rect((568, 114, 300, 370), self.SILVER, 20, 1)
        self.text("Head direction", "heading", self.INK, (592, 137))
        self.text(f"{share:.1%}" if share is not None else "—",
                  "metric", self.PLUM, (592, 173))
        self.text("Facing forward in tracked frames", "small", self.CHARCOAL, (593, 230))

        self.round_rect((592, 269, 252, 12), self.PEACH if tracked else self.SILVER, 6)
        if forward:
            self.round_rect((592, 269, max(1, round(252 * share)), 12), self.PLUM, 6)

        for y, label, value, swatch in (
            (305, "Forward", forward, self.PLUM),
            (336, "Turned", turned, self.PEACH),
            (386, "Without a pose estimate", untracked, self.SLATE),
            (432, "Frames processed", processed, None),
        ):
            if swatch:
                self.round_rect((593, y + 4, 11, 11), swatch, 4)
            self.text(label, "body", self.CHARCOAL, (614 if swatch else 593, y))
            self.text(f"{value:,}", "button", self.INK, (844, y), "topright")
        pg.draw.line(self.screen, self.SILVER, (592, 370), (844, 370))
        pg.draw.line(self.screen, self.SILVER, (592, 416), (844, 416))

        pg.draw.line(self.screen, self.SILVER, (32, 507), (868, 507))
        busy = state == "working"
        hovering = not busy and self.button.collidepoint(pg.mouse.get_pos())
        if hovering != self.hand_cursor:
            try:
                pg.mouse.set_cursor(pg.SYSTEM_CURSOR_HAND if hovering else pg.SYSTEM_CURSOR_ARROW)
            except pg.error:
                pass
            self.hand_cursor = hovering

        self.hover += (float(hovering) - self.hover) * min(1.0, dt / 0.10)
        hover_color = (92, 55, 74)
        background = tuple(round(start + (end - start) * self.hover)
                           for start, end in zip(self.PLUM, hover_color))
        if self.keyboard_focus and not busy:
            self.round_rect(self.button.inflate(8, 8), self.PLUM, 16, 2)
        self.round_rect(self.button, self.SILVER if busy else background, 12)
        label = "Analyzing video" if busy else "Analyze another" if processed else "Choose video"
        self.text(label, "button", self.INK if busy else self.WHITE, self.button.center, "center")

        messages = {
            "idle": "Enter to choose a file",
            "working": "Processing frames…",
            "complete": "Analysis complete",
            "untracked": "Analysis complete · No pose estimates",
            "invalid": "Couldn’t open this file. Choose another video.",
            "empty": "No readable frames. Choose another video.",
        }
        self.text(messages[state], "body", self.CHARCOAL, (868, 561), "midright")
        if busy:
            track = pg.Rect(32, 601, 836, 3)
            self.round_rect(track, self.SILVER, 2)
            phase = pg.time.get_ticks() % 1600 / 1600
            marker = pg.Rect(track.left + round((track.width - 112) * phase), track.top, 112, 3)
            self.round_rect(marker, self.PLUM, 2)
        pg.display.flip()


def run(focal_length):
    import cv2
    import dlib
    import mediapipe as mp
    import numpy as np
    import pygame

    import reference_world as world
    from drawFace import draw

    if not PREDICTOR_PATH.is_file():
        raise FileNotFoundError(f"Missing landmark model: {PREDICTOR_PATH}")

    predictor = dlib.shape_predictor(str(PREDICTOR_PATH))
    face_model = world.ref3DModel()
    distortion = np.zeros((4, 1), dtype=np.float64)

    def annotate(frame, detector):
        height, width = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        detections = detector.process(rgb).detections or []
        if not detections:
            return None

        # Track the largest detected face when several people are visible.
        boxes = [item.location_data.relative_bounding_box for item in detections]
        box = max(boxes, key=lambda item: item.width * item.height)
        left = max(0, int(box.xmin * width))
        top = max(0, int(box.ymin * height))
        right = min(width - 1, int((box.xmin + box.width) * width))
        bottom = min(height - 1, int((box.ymin + box.height) * height))
        if right <= left or bottom <= top:
            return None

        shape = predictor(rgb, dlib.rectangle(left, top, right, bottom))
        points = np.asarray(world.ref2dImagePoints(shape), dtype=np.float64).reshape(-1, 2)
        focal = focal_length if focal_length is not None else width
        camera = np.array(
            [[focal, 0, width / 2], [0, focal, height / 2], [0, 0, 1]],
            dtype=np.float64,
        )
        success, rotation, translation = cv2.solvePnP(
            face_model, points, camera, distortion
        )
        if not success:
            return None

        draw(frame, shape)
        projected, _ = cv2.projectPoints(
            np.array([[0.0, 0.0, 1000.0]]), rotation, translation, camera, distortion
        )
        endpoint = projected.reshape(2)
        if np.isfinite(endpoint).all() and np.abs(endpoint).max() < 2**30:
            cv2.line(frame, tuple(map(int, points[0])), tuple(map(int, endpoint)),
                     (110, 220, 0), 2, cv2.LINE_AA)
        matrix, _ = cv2.Rodrigues(rotation)
        yaw = cv2.RQDecomp3x3(matrix)[0][1]
        if not np.isfinite(yaw):
            return None
        return abs(yaw) <= 15

    pygame.init()
    capture = None
    try:
        dashboard = Dashboard(pygame)
        clock = pygame.time.Clock()
        preview = None
        processed = forward = untracked = 0
        state = "idle"

        with mp.solutions.face_detection.FaceDetection(
            min_detection_confidence=0.5
        ) as detector:
            while True:
                dt = clock.tick(60) / 1000
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        return
                    keyboard_choose = False
                    mouse_choose = False
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_TAB:
                            dashboard.keyboard_focus = not dashboard.keyboard_focus
                        keyboard_choose = event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) or (
                            event.key == pygame.K_SPACE and dashboard.keyboard_focus
                        )
                    if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                        dashboard.keyboard_focus = False
                        mouse_choose = dashboard.button.collidepoint(event.pos)
                    if capture is None and (keyboard_choose or mouse_choose):
                        path = choose_video()
                        if path:
                            capture = cv2.VideoCapture(path)
                            preview = None
                            processed = forward = untracked = 0
                            state = "working"
                            if not capture.isOpened():
                                capture.release()
                                capture = None
                                state = "invalid"

                if capture is not None:
                    ok, frame = capture.read()
                    if not ok:
                        capture.release()
                        capture = None
                        if not processed:
                            state = "empty"
                        elif processed == untracked:
                            state = "untracked"
                        else:
                            state = "complete"
                    else:
                        processed += 1
                        try:
                            facing_forward = annotate(frame, detector)
                        except cv2.error:
                            facing_forward = None
                        if facing_forward is None:
                            untracked += 1
                        elif facing_forward:
                            forward += 1

                        height, width = frame.shape[:2]
                        scale = min((dashboard.viewport.width - 24) / width,
                                    (dashboard.viewport.height - 24) / height)
                        frame = cv2.resize(
                            frame, (max(1, int(width * scale)), max(1, int(height * scale)))
                        )
                        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        preview = pygame.surfarray.make_surface(rgb.swapaxes(0, 1))

                dashboard.draw(preview, processed, forward, untracked, state, dt)
    finally:
        if capture is not None:
            capture.release()
        pygame.quit()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-f", "--focal", type=float, help="Camera focal length in pixels")
    args = parser.parse_args()
    if args.focal is not None:
        import math
        if not math.isfinite(args.focal) or args.focal <= 0:
            parser.error("--focal must be a finite positive number")
    try:
        run(args.focal)
    except (ImportError, FileNotFoundError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
