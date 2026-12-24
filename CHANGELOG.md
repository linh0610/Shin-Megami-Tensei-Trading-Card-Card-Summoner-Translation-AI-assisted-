# Changelog

## v0.2.0

- Replaced the player name keyboard with English letters, numbers and punctuation. Choose AZ, LC or 12 to move a group to the first column.
- Restored 147 skipped script entries and translated 24 deck names. Changed the player caption from Evil to You.
- Revised the classroom, practice duel, MAG, SP, fusion, phase, flying, alignment, F-Break and Beginner Battle dialogue against Ice-Raptor's Chapter 1 walkthrough. Corrected references to Dawon.
- Redrew classroom diagrams and battle labels. Repacked compressed graphics to their original byte counts to prevent blank screens.
- Verified the IPS against a clean Japanese ROM (CRC32 85264877). The patched ROM has CRC32 D590E8CB.

The playtest covered mixed-case name entry, classroom demonstrations, the six-turn training victory, MAG comparison and the beginning of the second practice battle. Screenshots were captured in RetroArch with Gambatte. Later lessons and tournament changes still need in-game verification. Some card graphics, victory art and other UI labels retain Japanese. Back up saves before updating.

![Player name](screenshots/v0.2.0/name.png) ![Classroom](screenshots/v0.2.0/classroom.png) ![Attack power](screenshots/v0.2.0/attack.png) ![Turn income](screenshots/v0.2.0/turn.png) ![MAG comparison](screenshots/v0.2.0/mag.png)

## v0.1.0

- Fixed lowercase English appearing as kana in the prologue by repacking the opening font.
- Corrected shifted speaker and battle names from record 483 onward. Midori and Mayumi use Mido and Mayu in the shared five-character portrait captions and battle name table.
- Revised the prologue and opening Academy conversation with reference to Ice-Raptor's Chapter 1 walkthrough.
- Added a build check for the original Japanese ROM (CRC32 85264877).

Apply the IPS to a clean Japanese copy. Back up existing saves first. Tested from a new game through Taizo's introduction using RetroArch's Gambatte core. Verified the IPS reproduces the tested ROM.

Known issues include kana on the name entry screen and inconsistent rendering of names entered with kana. Select AB for English names. Later chapters, other portrait captions and battle text still need review.

![Opening](screenshots/v0.1.0/opening.png) ![Midori](screenshots/v0.1.0/midori.png) ![Mayumi](screenshots/v0.1.0/mayumi.png) ![Taizo](screenshots/v0.1.0/taizo.png)
