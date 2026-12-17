"""Import the content in `content/` into the database as a release (Step 3).

    load_content(repo_root) -> ContentBundle      read and validate every file, no database
    import_bundle(session, bundle) -> ImportResult write one release, or reuse an identical one
    activate_release(session, release_id)          make a release the one learners see

The importer never reads problems/*/reference.py and never touches the audio files; audio is
copied to storage separately (`thinktrace-api upload-audio`).
"""

from thinktrace_api.content_import.loaders import ContentBundle, load_content
from thinktrace_api.content_import.source import ContentError
from thinktrace_api.content_import.writer import ImportResult, activate_release, import_bundle

__all__ = ["ContentBundle", "ContentError", "ImportResult", "activate_release", "import_bundle", "load_content"]
