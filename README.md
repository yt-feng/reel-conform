# Reel Conform

A small command-line pipeline for mastering portrait edits from irregularly timed camera frames. The assembly clock comes from a shot list and an audio edit list. Both must end at the same timestamp.

The input directory contains a dry dialogue track, expression curves, JPEG takes and the two edit lists. A trusted project supplies three Python modules for audio mixing, scene composition and decoded-frame inspection. Each accepts a numeric edit index. The resulting H.264 master must have stereo AAC, a 1080 × 1920 canvas at 24 fps, a matching subtitle file and a poster.

## Running on GitHub Actions

The owner can dispatch the workflow on main with a JSON list of slots. A short-lived EDIT_SPEC repository secret holds a base64-encoded JSON envelope. It contains a source archive URL, a file-to-Git-object map, project directory, an age recipient public key and a slots object. Each slot contains an index and a list of packets with temporary download URLs and SHA-256 digests. Use only reviewed project modules because they run as code.

The runner checks every selected blob and packet before mixing or rendering. It records checksums, stream data and diagnostic output in a recipient-encrypted tar archive with one-day retention. Open the archive with age on the recipient machine. Do not put account credentials, identities, media or signed URLs into the repository, workflow inputs or logs.
