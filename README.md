# MapleAI

MapleAI is a Windows program that plays MapleStory on private servers. It reads the game screen, finds your
character on the minimap, and plays by pressing keys, following a route of points that you set for each map.

> It only presses keys and reads pixels; it never touches the game's memory. Whether a server allows automation is
> up to that server. Use it at your own risk.

## Screenshots

**View:** the live minimap, the Live panel, the Activity Log and the attack speed presets.

![View tab](docs/screenshots/view.png)

**Edit:** the minimap with its zones, the routine and the recorded positions.

![Edit tab](docs/screenshots/edit.png)

**Settings:** the skills table, controls, item buffs, pets and the Safety card.

![Settings tab](docs/screenshots/settings.png)

## What it does

- **Follows a route.** You place points on the minimap. At each point MapleAI fights, then heads for the next one.
  The visiting order is shuffled each round, so it doesn't just ping-pong between the same two spots.
- **Fights with chains.** A background loop presses your main attack skills back to back while you travel and fight,
  and your cooldown skills are cast as soon as they are ready. Key presses are throttled, with random hold and gap
  times and a hard limit per second (Careful 6, Balanced 7 or Fast 9 presses a second).
- **Moves quickly.** It uses flash jump (a double jump, with Up held to go higher) or, for classes that teleport,
  Teleport. Rope Lift is used when a class has it, and flash jump with Up is the fallback.
- **Handles runes.** It reads the minimap for a rune, and as soon as one shows up it stops all attacking, walks to
  the rune, lines up with it, presses your Interact key and enters the arrows. The arrow solver runs on your own PC
  from a screenshot. There is no online service, no API key and no `.env` file.
- **Works for many classes.** There is a command book for every class on [Grandis Library](https://www.grandislibrary.com/classes),
  with the damaging active skills of each job, including V and HEXA versions. Open **Settings > Skills** to add or
  remove skills, change their keys, cooldowns and roles, or clear a key you don't use.
- **Remembers things.** Your points are saved per map, along with your last command book, your skill
  list and your key bindings. They are all there again the next time you start.
- **Watches for other players.** While it runs, MapleAI looks for other players' dots on the minimap: red for
  strangers, orange for party members and pale blue for guild members (yellow is you, green is an NPC). Each kind
  has its own reaction in Settings > Safety: ignore, warn, pause until they leave, stop, or close the game. All
  three close the game by default, so turn it off or change a reaction if that isn't what you want.
- **Notices a death or a move.** If the revive window shows up (your character died), or an NPC marker appears on
  the minimap that was not there when you started (your character was most likely moved to another map), it reacts
  the same way: it stops, can end the game, plays the sound and tells you why. Both have their own setting in
  Settings > Safety.
- **Plays sounds.** One sound when it starts, another when it stops and another when a rune appears.

## The window

- **View:** Start/Stop, a live minimap, the character's position, what it is heading for, rune status, uptime and
  runes solved, the attack speed presets, a *Chain skills while moving* tick box and an activity log.
- **Edit:** the routine (points and their commands), an editor for the selected point, a larger minimap, the
  current position and a list of recorded positions. Recording a position can add it to the routine for you.
- **Settings:** the controls (Start/stop, Record position, Interact, Compact mode), the Safety reactions, your in-game key bindings,
  item buffs, pets and the skills table.
- **File:** load a command book or a routine. **Update:** keep this folder in sync with your GitHub repo.
- **Compact mode:** the round button between the menus and the tabs (or its hotkey, F6 by default) shrinks the
  window to just the essentials of each tab and back. The layout follows the window size: drag the edges and it
  switches when the window gets small, and a maximized window always shows the full layout. In compact mode the
  View tab shows the attack speed as three small icons (turtle, dog, rabbit).
- **Themes:** the **Theme** menu changes the colors while the program is open. There are thirteen, from the default
  ruby to high contrast ones (Neon Yellow, Neon Green, Neon Red, Neon Blue, High Contrast), Neon Blue Red and Rainbow, where every
  panel gets its own neon color.

## Setting it up

1. Install **Python 3.10** for Windows, then in this folder run `pip install -r requirements.txt`.
2. Run `python setup.py` once. It puts a **MapleAI** shortcut on your desktop that starts MapleAI as administrator.
   Or run `python main.py` yourself from this folder in an administrator terminal.
3. In MapleStory, make sure the minimap is showing in the top-left of the game and nothing covers it (this includes
   the MapleAI window). It also helps to hide damage numbers, so nothing covers the rune arrows.
   If the game isn't open yet, a small window says MapleAI is waiting for the minimap. Open the game and log into
   a map, and the main window appears by itself. This only happens at start-up, never when you change maps.
4. Pick your class under **Command Book** in the View tab. Then open **Settings > Skills** and give each skill you
   use the same key it has in the game. Skills with no key are never pressed. Set **Interact** to your NPC/Gather
   key. MapleAI can't press Alt, so use a normal key for it.
5. Place your points (see below). Press **Start** (or Insert), with the game window in front.

## Placing points

Move your character to a spot, press the **Record position** key (F7 by default) and a point is added at that
spot. Use points on the platforms you want to hunt on, in a loop. Selecting a point in the Edit tab shows its
details and lets you change them. You don't have to place points at all: when you press Start on a map with no saved
points, MapleAI reads the live minimap, finds the platforms and places the points itself (stand on the bottom
level first). It also does this again by itself after a map change. Points you place yourself are saved for that
map (MapleAI recognises a map by how its minimap looks) and are used first when you come back.

## Keeping it up to date

**Update > MapleAI on GitHub** shows what has changed here and on GitHub.
- **Refresh** checks again, **Update** downloads newer changes and keeps your edits on top.
- **Push** uploads your changes (class books included). It never uploads `.env`, logs, screenshots or the rest of
  your `resources` folder (routines, layouts, saved keys).
- **Rebuild** makes this folder match GitHub exactly. It erases your edits to tracked files, so it asks first.

## Command books

Each class has a Python file in `resources/command_books`. They are generated from `tools/class_data.py` by
`tools/make_books.py`, and Thunder Breaker's book is written by hand. You can drop your own book into the folder and
it appears in the dropdown. The first lines of each file hold the skills, and the skills table in Settings changes them
without touching the file.

Things to know:
- Every key starts empty (except Jump on space and Teleport on `a`), so set yours before the first run.
- Some cooldowns are estimates. They are marked `# estimate` in the book, and you can change any cooldown in Settings.
- Blaze Wizard, Beast Tamer, Kinesis, Lara, Bishop, Fire/Poison and Ice/Lightning use Teleport. Everyone else uses
  flash jump.

## Known limits

- It does not look for monsters. It fights wherever its route takes it, so points on busy platforms matter.
- It can only find the minimap at the top-left of the game, and only while a map is showing (not the login screen).
- Windows only, and the game should be running in a normal window with a fixed size.
- Rune solving is read from the screen, so anything drawn over the four arrows can make it fail. It saves a copy
  of those frames in `failed_detections` so you can look at them.
- If a key press doesn't reach the game, start MapleAI as administrator.

## Folders

- `src/` the program and window code. `assets/` pictures, sounds and fonts. `tools/` the book generator.
- `resources/` command books, routines, layouts and saved keys. `.settings/` saved choices (not uploaded).
