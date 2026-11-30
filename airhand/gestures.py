"""Pure gesture recognizer. Produces actions, never touches the desktop."""
from dataclasses import dataclass
import math


@dataclass
class Sample:
    x: float
    y: float
    left: float
    right: float
    scroll: bool
    scroll_y: float


def sample(points, width, height):
    if len(points) != 21 or not all(math.isfinite(v) for p in points for v in p[:2]):
        raise ValueError('Invalid landmarks')
    def dist(a,b):
        return math.hypot((points[a][0]-points[b][0])*width,
                          (points[a][1]-points[b][1])*height)
    palm = dist(5,17)
    if palm < 18:
        raise ValueError('Move your hand a little closer')
    extended = lambda tip,pip: dist(tip,0) > dist(pip,0)*1.15
    scroll = (extended(8,6) and extended(12,10) and not extended(16,14)
              and not extended(20,18))
    return Sample(points[8][0],points[8][1],dist(4,8)/palm,dist(4,12)/palm,
                  scroll,(points[8][1]+points[12][1])/2)


class Engine:
    def __init__(self,settings):
        self.s = settings
        self.reset()

    def reset(self):
        self.mode = 'neutral'
        self.since = None
        self.ready = False
        self.pinch_kind = None
        self.pinch_at = None
        self.releasing = None
        self.dragging = False
        self.xy = None
        self.last_t = None
        self.scroll_y = None
        self.scroll_accum = 0.

    def update(self,p,now):
        actions = []
        # Opening the hand after arming is required before any action.
        if not self.ready:
            if min(p.left,p.right) > self.s.pinch+.18:
                self.since = now if self.since is None else self.since
                if now-self.since >= .25:
                    self.ready = True
            else:
                self.since = None
            return actions, 'Open your pinch to begin'
        dt = min(.15,max(.001,now-self.last_t)) if self.last_t is not None else .033
        self.last_t = now
        target = (min(1,max(0,(p.x-self.s.left)/(self.s.right-self.s.left))),
                  min(1,max(0,(p.y-self.s.top)/(self.s.bottom-self.s.top))))
        a = 1-math.exp(-dt/self.s.smoothing)
        if self.xy is None:
            self.xy = target
        else:
            self.xy = tuple(old+a*(new-old) for old,new in zip(self.xy,target))
        # Pinch state with distinct close/release thresholds and stable release.
        if self.pinch_kind:
            distance = p.left if self.pinch_kind == 'left' else p.right
            if distance > self.s.pinch+.16:
                self.releasing = now if self.releasing is None else self.releasing
                if now-self.releasing >= .06:
                    if self.dragging:
                        actions.append(('up',))
                    elif self.releasing-self.pinch_at >= .075:
                        actions.append(('click',self.pinch_kind))
                    self.pinch_kind = None
                    self.dragging = False
                    self.releasing = None
                    # Keep this frame anchored; resume pointing on next frame.
                    return actions, 'Click'
            else:
                self.releasing = None
            if self.pinch_kind == 'left' and not self.dragging and self.releasing is None:
                if now-self.pinch_at >= self.s.drag_delay:
                    actions.append(('down',))
                    self.dragging = True
                    self.xy = self.anchor
            if self.dragging:
                actions.append(('move',*self.xy))
                return actions, 'Dragging — release pinch to drop'
            return actions, 'Pinching — hold for drag' if self.pinch_kind == 'left' else 'Right pinch — release to click'
        if p.left < self.s.pinch or (self.s.right_enabled and p.right < self.s.pinch*.9):
            self.pinch_kind = 'left' if p.left < self.s.pinch else 'right'
            self.pinch_at = now
            self.anchor = self.xy
            self.scroll_y = None
            self.scroll_accum = 0
            self.mode = 'point'
            return [], 'Pinching'
        if p.scroll and self.s.scroll_enabled:
            if self.mode != 'scroll':
                self.mode, self.since = 'scroll', now
                self.scroll_y = p.scroll_y
                self.scroll_accum = 0
            if now-self.since < .15:
                self.scroll_y = p.scroll_y
                return [], 'Hold two-finger pose to scroll'
            self.scroll_accum += (self.scroll_y-p.scroll_y)*24*self.s.scroll_speed
            self.scroll_y = p.scroll_y
            steps = max(-5,min(5,int(self.scroll_accum)))
            if steps:
                actions.append(('scroll',steps))
                self.scroll_accum -= steps
            return actions, 'Scrolling'
        if self.mode == 'scroll':
            self.mode = 'point'
            self.xy = target
        actions.append(('move',*self.xy))
        return actions, 'Pointing'
