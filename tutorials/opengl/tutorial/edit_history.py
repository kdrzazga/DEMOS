from collections import deque


class EditHistory:
    def __init__(self):
        self.most_steps = 300
        self.undo_states = deque(maxlen=self.most_steps)
        self.redo_states = []
        self.open_group = None

    def remember(self, state, group):
        if group is None or group != self.open_group:
            self.undo_states.append(state)
        self.open_group = group
        self.redo_states.clear()

    def close_group(self):
        self.open_group = None

    def undo(self, current_state):
        self.close_group()
        if not self.undo_states:
            return current_state
        self.redo_states.append(current_state)
        return self.undo_states.pop()

    def redo(self, current_state):
        self.close_group()
        if not self.redo_states:
            return current_state
        self.undo_states.append(current_state)
        return self.redo_states.pop()
