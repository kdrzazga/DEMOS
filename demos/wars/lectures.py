import os
import re

import pygame


class LectureTexts:
	def __init__(self, path):
		self.words_per_minute = 150.0
		self.unknown_seconds = 35.0
		with open(path, encoding="utf-8") as text_file:
			blocks = text_file.read().strip().split("\n\n")
		self.texts = {self._key(title): text for title, _, text in (block.partition("\n") for block in blocks)}

	@staticmethod
	def _key(title):
		return "".join(re.findall(r"[a-z]+", title.lower().replace(" - ", " and ")))

	def estimated_seconds(self, war):
		text = self.texts.get(self._key(war.name))
		return len(text.split()) * 60.0 / self.words_per_minute if text else self.unknown_seconds


class Lectures:
	def __init__(self, wars, resources, folder, texts_path):
		self.extensions = (".mp3", ".ogg", ".wav", ".flac")
		self.recordings = [self._own_recording(resources, war) or self._recording(folder, number)
		                   for number, war in enumerate(wars, 1)]
		texts = LectureTexts(texts_path)
		self.seconds = [recording.get_length() if recording else texts.estimated_seconds(war)
		                for war, recording in zip(wars, self.recordings)]

	def _own_recording(self, resources, war):
		if not war.folder or not pygame.mixer.get_init():
			return None
		folder = os.path.join(resources, war.folder)
		for file_name in sorted(os.listdir(folder)):
			if file_name.lower().endswith(self.extensions):
				return pygame.mixer.Sound(os.path.join(folder, file_name))
		return None

	def _recording(self, folder, number):
		if not pygame.mixer.get_init() or not os.path.isdir(folder):
			return None
		for file_name in sorted(os.listdir(folder)):
			leading_number = re.match(r"\d+", file_name)
			if leading_number and int(leading_number.group()) == number and file_name.lower().endswith(self.extensions):
				return pygame.mixer.Sound(os.path.join(folder, file_name))
		return None

	def missing_numbers(self):
		return [number for number, recording in enumerate(self.recordings, 1) if recording is None]


class Narrator:
	def __init__(self, timeline, lectures):
		self.timeline = timeline
		self.recordings = dict(zip(timeline.moments, lectures.recordings))
		self.fade_milliseconds = 200
		self.moment = None
		self.spoken = False

	def update(self, time):
		moment = self.timeline.moment_at(time)
		if moment is not self.moment:
			self.silence()
			self.moment = moment
			self.spoken = False
		if moment is None or self.spoken or time < moment.lecture_start:
			return
		self.spoken = True
		recording = self.recordings[moment]
		if recording is not None and time < moment.lecture_end:
			recording.play()

	def silence(self):
		recording = self.recordings.get(self.moment)
		if recording is not None:
			recording.fadeout(self.fade_milliseconds)
