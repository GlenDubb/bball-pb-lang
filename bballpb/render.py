"""Turn a Timeline into images."""

import cv2 as cv

from .drawing import draw_action, draw_basketball, draw_player


class Renderer:
    def __init__(self, court, timeline):
        self.court = court
        self.timeline = timeline
        self._diagrams = {}

    def diagram(self, plan):
        """Court with every action line of the phase drawn (no players)."""
        if plan.label not in self._diagrams:
            img = self.court.image.copy()
            for segments in plan.segments.values():
                for seg in segments:
                    start = self.court.pos(seg.action['start_grid'])
                    draw_action(img, seg.action['action'], start,
                                plan.target_positions(seg, self.court), self.court.basket)
            self._diagrams[plan.label] = img
        return self._diagrams[plan.label]

    def frame(self, index, t):
        """Phase `index` at time t (0..1)."""
        plan = self.timeline.phases[index]
        img = self.diagram(plan).copy()
        for player in plan.players():
            pos = plan.player_pos(player, t)
            if pos is not None:
                draw_player(img, pos, player)
        for ball in plan.ball_events:
            pos, _ = plan.ball_at(ball, t)
            if pos is not None:
                draw_basketball(img, pos)
        title = f"Phase {index + 1} of {len(self.timeline.phases)} ({plan.label})"
        cv.putText(img, title, (10, 30), cv.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2, cv.LINE_AA)
        return img

    def static(self, index):
        """Classic playbook diagram: lines plus players where the phase starts."""
        return self.frame(index, 0.0)

    def frames(self, frames_per_phase):
        """Yield (phase_index, frame_index, image) for the whole play."""
        for i in range(len(self.timeline.phases)):
            for f in range(frames_per_phase):
                t = f / (frames_per_phase - 1) if frames_per_phase > 1 else 1.0
                yield i, f, self.frame(i, t)
