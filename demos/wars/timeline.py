from bisect import bisect_right

from demos.wars.globe_orientation import GlobeOrientation
from lib.easing import clamp01, ease


class WarMoment:
	def __init__(self, war, travel_start, arrival, lecture_start, lecture_end, departure, longitude):
		self.war = war
		self.travel_start = travel_start
		self.arrival = arrival
		self.lecture_start = lecture_start
		self.lecture_end = lecture_end
		self.departure = departure
		self.longitude = longitude

	@property
	def orientation(self):
		return GlobeOrientation(self.longitude, self.war.latitude)


class Timeline:
	def __init__(self, wars, lecture_seconds):
		self.opening_year = 1945
		self.closing_year = 2027
		self.opening_longitude = 40.0
		self.intro_seconds = 7.5
		self.travel_seconds = 1.5
		self.pause_before_lecture = 0.8
		self.pause_after_lecture = 1.2
		self.counting_to_today_seconds = 5.0
		self.turn_to_pile_seconds = 8.0
		self.closing_spin_speed = 4.0
		self.moments = self._schedule(wars, lecture_seconds)
		self.travel_starts = [moment.travel_start for moment in self.moments]
		self.last_departure = self.moments[-1].departure
		self.today_reached = self.last_departure + self.counting_to_today_seconds
		self.pile_reached = self.today_reached + self.turn_to_pile_seconds

	def _schedule(self, wars, lecture_seconds):
		moments = []
		travel_start, longitude = self.intro_seconds, self.opening_longitude
		for war, seconds in zip(wars, lecture_seconds, strict=True):
			arrival = travel_start + self.travel_seconds
			lecture_start = arrival + self.pause_before_lecture
			lecture_end = lecture_start + seconds
			departure = lecture_end + self.pause_after_lecture
			longitude += self._shortest_turn(longitude, war.longitude)
			moments.append(WarMoment(war, travel_start, arrival, lecture_start, lecture_end, departure, longitude))
			travel_start = departure
		return moments

	@staticmethod
	def _shortest_turn(start, end):
		return (end - start + 180.0) % 360.0 - 180.0

	def _moment_index(self, time):
		return bisect_right(self.travel_starts, time) - 1

	def moment_at(self, time):
		index = self._moment_index(time)
		return self.moments[index] if index >= 0 else None

	def orientation_at(self, time):
		index = self._moment_index(time)
		if index < 0:
			return GlobeOrientation(self.opening_longitude, self.moments[0].war.latitude)
		moment = self.moments[index]
		previous_longitude, previous_latitude = self.opening_longitude, moment.war.latitude
		if index > 0:
			previous_longitude = self.moments[index - 1].longitude
			previous_latitude = self.moments[index - 1].war.latitude
		progress = ease((time - moment.travel_start) / self.travel_seconds)
		longitude = previous_longitude + (moment.longitude - previous_longitude) * progress
		latitude = previous_latitude + (moment.war.latitude - previous_latitude) * progress
		return GlobeOrientation(longitude - self._closing_spin(time), latitude)

	def _closing_spin(self, time):
		seconds = max(0.0, time - self.last_departure)
		return self.closing_spin_speed * seconds * clamp01(seconds / self.counting_to_today_seconds)

	def year_at(self, time):
		index = self._moment_index(time)
		if index < 0:
			return float(self.opening_year)
		if time >= self.last_departure:
			progress = clamp01((time - self.last_departure) / self.counting_to_today_seconds)
			last_start = self.moments[-1].war.first_year
			return last_start + (self.closing_year - last_start) * progress
		moment = self.moments[index]
		previous_year = self.moments[index - 1].war.first_year if index > 0 else self.opening_year
		progress = clamp01((time - moment.travel_start) / self.travel_seconds)
		return previous_year + (moment.war.first_year - previous_year) * progress

	def turn_to_pile(self, time):
		return ease((time - self.today_reached) / self.turn_to_pile_seconds)

	def neighbour_start(self, time, step):
		index = self._moment_index(time) + step
		if index < 0:
			return 0.0
		if index >= len(self.moments):
			return self.last_departure
		return self.moments[index].travel_start
