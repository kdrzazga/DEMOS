from itertools import count


class VersionSaver:
    def __init__(self, snippets_directory):
        self.snippets_directory = snippets_directory

    def save(self, snippet_name, source_text):
        snippet_path = self.snippets_directory / snippet_name
        for version_number in count(1):
            version_path = snippet_path.with_stem(f"{snippet_path.stem}_version{version_number}")
            try:
                with open(version_path, "x", encoding="utf-8") as version_file:
                    version_file.write(source_text)
            except FileExistsError:
                continue
            return version_path.name
