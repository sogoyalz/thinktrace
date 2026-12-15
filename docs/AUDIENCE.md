# Intended audience

**Decision (owner, 2026-12-15):** the initial release of ThinkTrace is designed for adults aged 18 and over.

- Do not market to minors, or design features specifically for them.
- No feature records or stores recordings of minors.
- The content (interview practice for technical roles) is written for adult learners: university students of
  18 and over, job seekers and working engineers.

**Why it matters:** the ElevenLabs Prohibited Use Policy (§1, version of 09 Oct 2026) bars apps or experiences
directed at under-18s without ElevenLabs' written approval. The generated audio is used inside ThinkTrace, so
the audience decision affects whether that audio may be used at all.

**Before supporting younger users:**

- check the provider terms that apply at that time;
- obtain any written approval those terms require;
- review the privacy rules for minors' data in each target region.

Nothing in the current design assumes this will happen.

**Related:** audio distribution rights are still unconfirmed, so all audio stays private
(`content/audio/rights.json`). The software license does not apply to the generated audio.
