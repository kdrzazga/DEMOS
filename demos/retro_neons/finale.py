from demos.retro_neons.balloon_tour import ContinuedShot, Cut, CutTour, StillShot
from lib.vector3 import Vector3


class ClosingTour(CutTour):

    def __init__(self, balloon_tour, balloon_tour_seconds, screen_view, field_of_view, view_aspect, schedule):
        super().__init__()
        self.screen_share_of_view = 0.85
        self.high_eye = Vector3(19.0, 85.0, -14.0)
        self.high_target = Vector3(19.0, 0.0, -33.0)
        distance = screen_view.distance_filling(self.screen_share_of_view, field_of_view, view_aspect)
        screen_eye = screen_view.center + screen_view.normal * distance
        self.cuts = (Cut(-1.0, 0.5, ContinuedShot(balloon_tour, balloon_tour_seconds - 1.0)),
                     Cut(0.0, schedule.zooming_seconds, StillShot(screen_eye, screen_view.center)),
                     Cut(schedule.rising_start - schedule.zooming_start, schedule.rising_seconds,
                         StillShot(self.high_eye, self.high_target)))


class FinaleSchedule:

    def __init__(self):
        self.ball_joining_seconds = 4.0
        self.ball_on_screen_seconds = 5.0
        self.parading_seconds = 5.0
        self.zooming_seconds = 4.0
        self.writing_before_arrival_seconds = 0.5
        self.reading_seconds = 9.0
        self.gathering_after_zooming_start = 1.0
        self.rising_seconds = 4.0
        self.muting_seconds = 4.0
        self.take_off_start = self.ball_on_screen_seconds
        self.zooming_start = self.take_off_start + self.ball_joining_seconds + self.parading_seconds
        self.writing_start = self.zooming_start + self.zooming_seconds - self.writing_before_arrival_seconds
        self.gathering_start = self.zooming_start + self.gathering_after_zooming_start
        self.rising_start = self.zooming_start + self.zooming_seconds + self.reading_seconds
        self.end = self.rising_start + max(self.rising_seconds, self.muting_seconds)


class Finale:

    def __init__(self, neon, camera, balloon_tour, screen_view, field_of_view, view_aspect):
        self.neon = neon
        self.camera = camera
        self.balloon_tour = balloon_tour
        self.screen_view = screen_view
        self.field_of_view = field_of_view
        self.view_aspect = view_aspect
        self.schedule = None
        self.closing_tour = None
        self.elapsed = 0.0

    @property
    def finished(self):
        return self.schedule is not None and self.elapsed >= self.schedule.end

    @property
    def music_strength(self):
        if self.schedule is None:
            return 1.0
        muted_share = (self.elapsed - self.schedule.rising_start) / self.schedule.muting_seconds
        return 1.0 - min(max(muted_share, 0.0), 1.0)

    def update(self, seconds):
        if self.schedule is None:
            if self.neon.companion_balloon.joined:
                self._show_ball()
            return
        self.elapsed += seconds
        ball = self.neon.amiga_ball
        if self.elapsed >= self.schedule.take_off_start:
            ball.take_off()
        if self.closing_tour is None and self.elapsed >= self.schedule.zooming_start:
            self.closing_tour = ClosingTour(self.balloon_tour, self.camera.screen_tour_seconds, self.screen_view,
                                            self.field_of_view, self.view_aspect, self.schedule)
            self.camera.start_screen_tour(self.closing_tour)
        if self.elapsed >= self.schedule.gathering_start:
            self.neon.butterfly_swarm.dance_over_screen()
        if self.elapsed >= self.schedule.writing_start:
            self.neon.butterfly_screen.write_thanks()

    def _show_ball(self):
        self.schedule = FinaleSchedule()
        self.neon.butterfly_swarm.stop_releasing()
        self.neon.butterfly_screen.turn_black()
        self.neon.amiga_ball.show_on_screen()
