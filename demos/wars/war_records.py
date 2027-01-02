class War:
	def __init__(self, name, first_year, last_year, low_millions, high_millions, latitude, longitude, note="", folder=""):
		self.name = name
		self.first_year = first_year
		self.last_year = last_year
		self.low_millions = low_millions
		self.high_millions = high_millions
		self.latitude = latitude
		self.longitude = longitude
		self.note = note
		self.folder = folder

	@property
	def still_going_on(self):
		return self.last_year is None

	def years_text(self):
		if self.still_going_on:
			return f"since {self.first_year}"
		if self.last_year == self.first_year:
			return str(self.first_year)
		return f"{self.first_year} - {self.last_year}"

	def toll_text(self):
		return dead_text(self.low_millions, self.high_millions)


def count_text(millions):
	if millions >= 1.0:
		return f"{millions:g} million"
	return f"{round(millions * 1_000_000):,}"


def dead_text(low_millions, high_millions):
	if low_millions == high_millions:
		return f"about {count_text(high_millions)} dead"
	if low_millions >= 1.0:
		return f"{low_millions:g} to {high_millions:g} million dead"
	return f"{count_text(low_millions)} to {count_text(high_millions)} dead"


MOSTLY_HUNGER = "Mostly hunger and disease"
STILL_COUNTING = "The toll is still changing"

WARS = (
	War("Chinese Civil War", 1945, 1949, 2.5, 6.0, 35, 110, "Civilian deaths were barely counted", "chinese_civil"),
	War("Indochina War", 1946, 1954, 0.3, 0.8, 21, 105, folder="indochina"),
	War("Korean War", 1950, 1953, 1.5, 4.5, 38, 127),
	War("Algerian War", 1954, 1962, 0.3, 1.5, 36, 4),
	War("Vietnam War", 1955, 1975, 0.8, 3.4, 16, 107),
	War("First Sudanese Civil War", 1955, 1972, 0.5, 1.0, 6, 31),
	War("Nigeria - Biafra", 1967, 1970, 0.5, 3.0, 6, 7, MOSTLY_HUNGER),
	War("Cambodia", 1970, 1979, 1.8, 2.5, 12, 105, "Civil war and Khmer Rouge rule"),
	War("Bangladesh", 1971, 1971, 0.27, 3.0, 24, 90),
	War("Ethiopian Civil War", 1974, 1991, 0.8, 1.8, 12, 39, MOSTLY_HUNGER),
	War("Angolan Civil War", 1975, 2002, 0.5, 0.8, -12, 17),
	War("Mozambican Civil War", 1977, 1992, 0.6, 1.0, -18, 35, MOSTLY_HUNGER),
	War("Soviet-Afghan War", 1979, 1989, 0.6, 2.0, 34, 66),
	War("Iran-Iraq War", 1980, 1988, 0.35, 1.25, 31, 48),
	War("Second Sudanese Civil War", 1983, 2005, 1.9, 2.0, 8, 30, MOSTLY_HUNGER),
	War("Colombia", 1985, 2018, 0.45, 0.45, 4, -74, "About 122,000 more disappeared"),
	War("Rwanda", 1990, 1994, 0.5, 0.8, -2, 30, "Most died in the genocide of 1994"),
	War("Somali Civil War", 1991, None, 0.35, 1.0, 3, 45, MOSTLY_HUNGER),
	War("Second Congo War", 1998, 2003, 1.0, 5.4, -2, 27, MOSTLY_HUNGER),
	War("Afghanistan", 2001, 2021, 0.18, 0.54, 32, 65, "High figure includes hunger and disease"),
	War("Darfur and Sudan", 2003, None, 0.45, 0.7, 14, 27, STILL_COUNTING),
	War("Iraq War", 2003, 2011, 0.05, 0.75, 33, 44),
	War("Boko Haram insurgency", 2009, None, 0.35, 0.35, 12, 13, MOSTLY_HUNGER),
	War("Syrian Civil War", 2011, 2024, 0.53, 0.66, 35, 38),
	War("South Sudanese Civil War", 2013, 2018, 0.38, 0.38, 7, 31),
	War("Russo-Ukrainian War", 2014, None, 0.6, 0.9, 48, 37, STILL_COUNTING),
	War("Yemeni Civil War", 2014, None, 0.38, 0.38, 15, 44, "Mostly hunger and disease, to end of 2021"),
	War("Tigray War", 2020, 2022, 0.1, 0.6, 14, 39),
)
