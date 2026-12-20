"""Set new public times from horror/now.txt:  python horror/now.py <channel>. The history file follows at the next arrange()."""
import datetime, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "bot")]
import yt
from channels import CHANNELS

key = sys.argv[1]
todo = [l.split() for l in open(os.path.join(HERE, "now.txt"), encoding="utf-8") if l.split()[:1] == [key]]
if todo:
    if not yt.connected(key):
        sys.exit("not connected")
    yt.check(CHANNELS[key])
    for _, vid, when in todo:
        if when == "thumb":
            yt.set_thumb(vid, os.path.join(HERE, "thumbs", "now", vid + ".jpg"))
            print(f"::notice::{key} {vid} thumbnail set")
            continue
        st = yt.status(vid)
        if when == "show":  # unlisted, so the owner can watch it by link. First make sure the evening can be set again afterwards.
            at = st.get("publishAt")
            if st["privacyStatus"] == "private" and at:
                back = datetime.datetime.fromisoformat(at.replace("Z", "+00:00"))
                yt.set_time(vid, st, None, "unlisted")
                again = yt.set_time(vid, st, back)
                if not again.get("publishAt"):
                    print(f"::warning::{key} {vid} could not be scheduled again, now {again}")
                    sys.exit(1)
                st = yt.set_time(vid, st, None, "unlisted")
            print(f"::notice::{key} {vid} {st['privacyStatus']}, was planned for {at}")
            continue
        if when == "hide":  # back to private for good (the film is made again as a new upload)
            st = yt.set_time(vid, st, None)
            print(f"::notice::{key} {vid} now {st['privacyStatus']}")
            continue
        if st["privacyStatus"] == "public":
            print(f"::warning::{vid} is already {st['privacyStatus']}, left alone")
            continue
        st = yt.set_time(vid, st, None if when == "hold" else datetime.datetime.fromisoformat(when))
        print(f"::notice::{key} {vid} {st['privacyStatus']} until {st.get('publishAt')}")
