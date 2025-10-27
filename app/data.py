from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
JOB_NAMES_PATH = BASE_DIR / "job_to_full_names.json"
JOB_DESCRIPTIONS_PATH = BASE_DIR / "job-descriptions.md"


class JobData:
    def __init__(self) -> None:
        self.family_to_jobs: dict[str, list[str]] = {}
        self.family_to_description: dict[str, str] = {}
        self.family_to_tags: dict[str, list[str]] = {}
        self.job_to_family: dict[str, str] = {}
        self.family_lookup: dict[str, str] = {}
        self.tag_to_jobs: dict[str, list[str]] = {}
        self._load()

    @staticmethod
    def _normalize(value: str) -> str:
        return value.strip().lower()

    def _load(self) -> None:
        self.family_to_jobs = self._load_job_names(JOB_NAMES_PATH)
        descriptions, tags = self._parse_descriptions(JOB_DESCRIPTIONS_PATH)
        self.family_to_description = descriptions
        self.family_to_tags = tags

        job_to_family: dict[str, str] = {}
        tag_to_jobs: dict[str, list[str]] = defaultdict(list)

        for family, jobs in self.family_to_jobs.items():
            for job in jobs:
                job_to_family[self._normalize(job)] = family

            for tag in self.family_to_tags.get(family, []):
                tag_to_jobs[self._normalize(tag)].extend(jobs)

        self.job_to_family = job_to_family
        self.family_lookup = {
            self._normalize(family): family for family in self.family_to_description
        }
        # Ensure deterministic ordering and deduplicate job names per tag
        self.tag_to_jobs = {
            tag: sorted(dict.fromkeys(job_list)) for tag, job_list in tag_to_jobs.items()
        }

    @staticmethod
    def _load_job_names(path: Path) -> dict[str, list[str]]:
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        # Keep list ordering as-is but ensure values are lists of strings
        return {family: list(jobs) for family, jobs in data.items()}

    @staticmethod
    def _parse_descriptions(path: Path) -> tuple[dict[str, str], dict[str, list[str]]]:
        descriptions: dict[str, str] = {}
        tags_map: dict[str, list[str]] = {}

        current_family: str | None = None
        current_description_lines: list[str] = []
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.rstrip()
            if line.startswith("### "):
                if current_family is not None:
                    descriptions[current_family] = _clean_description(current_description_lines)
                current_family = line[4:].strip()
                current_description_lines = []
                tags_map.setdefault(current_family, [])
                continue

            if current_family is None:
                continue

            lower_line = line.lower()
            if lower_line.startswith("tags:"):
                tags_map[current_family] = [
                    tag.strip() for tag in line.split(":", 1)[1].split(",") if tag.strip()
                ]
            else:
                current_description_lines.append(line)

        if current_family is not None:
            descriptions[current_family] = _clean_description(current_description_lines)

        return descriptions, tags_map

    def find_family_description(self, candidate: str) -> str | None:
        normalized = self._normalize(candidate)
        family_name = self.family_lookup.get(normalized)
        if family_name:
            return self.family_to_description.get(family_name)

        family = self.job_to_family.get(normalized)
        if family:
            return self.family_to_description.get(family)
        return None

    def jobs_for_tag(self, candidate: str) -> list[str]:
        normalized = self._normalize(candidate)
        return self.tag_to_jobs.get(normalized, [])


def _clean_description(lines: list[str]) -> str:
    stripped_lines = _strip_blank_edges(lines)
    description = "\n".join(stripped_lines).strip()
    return description


def _strip_blank_edges(lines: list[str]) -> list[str]:
    start = 0
    end = len(lines)

    while start < end and not lines[start].strip():
        start += 1
    while end > start and not lines[end - 1].strip():
        end -= 1

    return lines[start:end]
