# K-Nest Goshiwon Finder - User Scenarios

Student: MD Rashedul Islam Sazal (202616321), Konkuk University. All data in this project is fictional.

## Actor
**Student** - an international student (for example from Bangladesh) who needs a goshiwon near campus.

## Requirements
| ID | Requirement |
|----|-------------|
| REQ-01 | The student can search rooms by area, university, maximum rent, room type, gender rule and Bangla-friendly flag. |
| REQ-02 | Every room gets a Housing Score (45% affordability, 30% deposit fit, 25% walking distance). |
| REQ-03 | The student can check lease risk = (debt + deposit) / building value x 100 (SAFE < 60, MODERATE 60-75, HIGH > 75). |
| REQ-04 | The student can calculate a 6-month cash runway including D-2 part-time work. |
| REQ-05 | The student can convert KRW / BDT / USD and update the stored rates. |
| REQ-06 | The student can add a room; wrong input is rejected and nothing is saved. |
| REQ-07 | Data survives a restart, and parallel users never get duplicate ids or lost updates. |

## SC-01 Normal: find a room and add a missing one
1. Student opens `/find`, chooses area *Hwayang-dong*, max rent 450,000 KRW.
2. System reads rooms from SQLite, scores them and shows them best score first.
3. Student opens a room (`/goshiwon/G001`) and sees move-in cost (rent + deposit).
4. Student knows a room that is not listed and opens `/add`, fills the form and submits.
5. System validates, saves the room in one transaction and redirects to `/goshiwon/C001`.

**Result:** the new room is visible to everyone and still there after a restart.

## SC-02 Exception: invalid input
1. Student submits `/add` with rent `-5` (or `abc`, unknown area, empty name).
2. System rejects the value before the database (HTTP 400, readable message).
3. Nothing is written. Room count stays the same.

## SC-03 Exception: two students change the rates at the same time
1. Student A and Student B both open the calculator (rate version 1).
2. A saves USD_KRW = 1450. Version becomes 2.
3. B saves USD_KRW = 1500 with the old version 1. The update matches 0 rows.
4. System answers HTTP 409 "Someone else changed the rates first. Reload and try again." No lost update.

## SC-04 Exception: program interrupted during a write
1. A write transaction is running and the process is stopped (Ctrl+C or error).
2. The transaction is rolled back. The database holds only the state from before the write.

## Diagrams
![use case](img/usecase.png)

![add room sequence](img/seq_add.png)

![rates sequence](img/seq_rates.png)
