# Changelog

## v0.3.0

- Restored 220 previously skipped script entries and translated 165 more deck names.
- Revised Dorao's tournament, the four Mitama rewards, the academy barrier, Taizo's rescue and postgame Highlander rules and tips. Standardized Dorao's name in dialogue and portrait labels.
- Translated LINK and the save overwrite warning. The default choice remains NO.
- Apply this IPS directly to the clean Japanese ROM (CRC32 85264877). The IPS round trip and both GBC checksums passed. Patched CRC32 is 2C94E98A.

**Testing and limits**

The Gambatte replay reached the MAG lesson. RetroArch captures below show the title and overwrite prompt using copied save data. No save deletion was confirmed.

![Title menu](screenshots/v0.3.0/title.png) ![Save warning](screenshots/v0.3.0/erase.png)

These three RetroArch previews show later script lines in a temporary classroom test scene. The speaker and location belong to the test scene. The IPS retains the original scene order.

![Rift dialogue preview](screenshots/v0.3.0/rift-preview.png) ![Highlander deck preview](screenshots/v0.3.0/deck-preview.png) ![Win condition preview](screenshots/v0.3.0/win-preview.png)

This is a partial translation through postgame. Both available saves were in the tutorials. Later progression, dialogue branches and link battles remain untested. The two latest walkthrough PDFs both cover Chapter 3, leaving Chapter 4 without a dedicated guide. Some graphics and labels still contain Japanese. Back up your save. The supplied Extras/Bugs guide warns of a possible freeze when speaking to Dorao in Stage 3. This report remains unverified.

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
