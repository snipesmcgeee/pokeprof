// PokeProf — Info Topics
// Hand-maintained since v0.52 (Excel + converter.html retired); last edited v0.60
// Topics: 12, plus WHATS_NEW (newest first) at the end

const INFO_TOPICS = [
  {
    "id": "Objectives",
    "title": "Objectives",
    "sections": [
      {
        "header": "Complete the Pokedex",
        "text": "Find every Pokemon through catching them through wild encounters, evolution, and breeding.",
        "progress": "pokedex"
      },
      {
        "header": "Pokemon League",
        "text": "Earn 8 gym badges from any Gym in Kanto, Johto and/or Hoenn, in any order, then take on the Elite Four to become the Champion!",
        "progress": "league"
      },
      {
        "header": "Collect Every Badge",
        "text": "Earn every gym badge in Kanto, Johto and Hoenn. Track each Aide's progress with 🏅 All on its badge row.",
        "progress": "badges"
      },
      {
        "header": "Defeat Red",
        "text": "After becoming the Champion, climb to the summit of Mt. Silver and defeat Red to earn the Legend Ribbon.",
        "progress": "red"
      },
      {
        "header": "Defeat Steven",
        "text": "After becoming the Champion, find Steven deep inside Meteor Falls and defeat him to earn the Steel Ribbon.",
        "progress": "steven"
      },
      {
        "header": "Shiny Hunting",
        "text": "There is a 1:4096 chance that you will encounter a \"shiny\" Pokemon, which you will catch with 100% success regardless of how many pokeballs you own and species cap. Collect them all!",
        "progress": "shiny"
      }
    ]
  },
  {
    "id": "Playable Characters",
    "title": "Playable Characters",
    "sections": [
      {
        "header": "Professor and Aides",
        "text": "You are the professor, your Aides work for you, but in practice it feels as though you are the Aides."
      },
      {
        "header": "Pokemon Owership",
        "text": "All Pokemon are owned by the Professor, but you will have full control to un/assign them to any Aide you wish."
      },
      {
        "header": "Item Ownership",
        "text": "All items that help you progress physically through the game like HMs and Badges are owned by each Aide individually. Consumable items like Potions, Balls, and TMs are owned by the Professor."
      }
    ]
  },
  {
    "id": "Dex Completion",
    "title": "Dex Completion",
    "sections": [
      {
        "header": "Field Research",
        "text": "Aides will automatically report all findings, and the Professor will update the Pokedex."
      },
      {
        "header": "Evolution",
        "text": "All possible evolution methods need to be confirmed or ruled out for all species."
      },
      {
        "header": "Item Evolution",
        "text": "Evolution items will be consumed automatically each time a successful method is discovered for each species."
      },
      {
        "header": "Evolution Thresholds",
        "text": "Friendship (220), Level [rule-out] (65), Use Move (any power; a move of the Pokémon's own type must be maxed)"
      },
      {
        "header": "Abilities",
        "text": "You will need to record every Ability for a Species to complete their Dex Page"
      }
    ]
  },
  {
    "id": "Cash Generation",
    "title": "Cash Generation",
    "sections": [
      {
        "header": "Rate",
        "text": "You will earn $1.00 per minute, plus an additional $0.01 for every 100 Pokemon you catch."
      }
    ]
  },
  {
    "id": "Level Caps",
    "title": "Level Caps",
    "sections": [
      {
        "header": "Calculation",
        "text": "Each Aide begins with a Level Cap of 15. Each of its first 8 badges raises it by 10, up to 95. Defeating the Elite Four raises it to 100."
      }
    ]
  },
  {
    "id": "Time",
    "title": "Time",
    "sections": [
      {
        "header": "Action Rate",
        "text": "When the game is open: 10 seconds. When the game is closed: 30 seconds."
      },
      {
        "header": "Day/Night",
        "text": "Day/Night cycles run off of your system time from 6-6."
      }
    ]
  },
  {
    "id": "Daycare",
    "title": "Daycare",
    "sections": [
      {
        "header": "Breeding Cycles",
        "text": "Dependant on species, roughly 5-10 minutes."
      },
      {
        "header": "Interaction",
        "text": "A rep must be present at a Day Care to interact via the Map: Kanto (next to Route 5), Johto (next to Route 34), the Sevii Islands (on Four Island) or Hoenn (next to Route 117 and at the Battle Resort). All five share the same slots and pairs."
      },
      {
        "header": "Slots",
        "text": "One slot for every Day Care you have discovered."
      },
      {
        "header": "Mechanics",
        "text": "Follows real breeding groups and rules."
      }
    ]
  },
  {
    "id": "Battles",
    "title": "Battles",
    "sections": [
      {
        "header": "Moveset",
        "text": "Moves are simplified to Type | Physical/Special | Power. Each species' teachable moves are based on their typical moveset."
      },
      {
        "header": "TMs",
        "text": "Earned each time a gym is defeated (multiple the first time, 1 thereafter). Can be used to Add, Change, or Upgrade moves, as many at a time as you choose."
      },
      {
        "header": "Gym Trainers",
        "text": "Up to 4 trainers stand before each gym leader. Once an Aide beats one, they stay beaten, and healing between fights is free. After the badge is earned, rematches are only the leader."
      },
      {
        "header": "Picking Moves",
        "text": "Optional: turn on \"I pick the moves\" before a watched battle. Switching Pokemon uses your turn, and a move can't be used three turns in a row. Battles while idle or away are always automatic."
      },
      {
        "header": "Engine",
        "text": "Simulates a standard battle engine outside of the simplified moves."
      }
    ]
  },
  {
    "id": "Map",
    "title": "Map",
    "sections": [
      {
        "header": "Starting Location",
        "text": "You start in Pallet Town (Kanto), New Bark Town (Johto) or Littleroot Town (Hoenn) and can only see the places right next to it."
      },
      {
        "header": "Exploration",
        "text": "Every time you enter a new location, your map will expand to show all newly adjacent locations. The map will dynamically expand to fit everything you have discovered."
      },
      {
        "header": "Accesibility",
        "text": "Some areas can only be travelled to if you have the requisite items. The map will show a dotted red line if you do not have the item, and dotted green if you do. You can click on a location to see which item is required."
      }
    ]
  },
  {
    "id": "Wild Encounters",
    "title": "Wild Encounters",
    "sections": [
      {
        "header": "Types",
        "text": "Each location shows you the types of encounters you can have: grass, surf, dive, fish, cave, rock-smash."
      },
      {
        "header": "Rate",
        "text": "When choosing a destination for a mission, there are editable boxes that allow you to weight each option. This does not need to add up to 100."
      },
      {
        "header": "Blocked",
        "text": "Certain encounters such as fishing are blocked until you have the requisite item."
      }
    ]
  },
  {
    "id": "Cheat Codes",
    "title": "Cheat Codes",
    "sections": [
      {
        "header": "Lock Evolution Path",
        "text": "If a Pokemon can evolve into multiple different paths, nicknaming it can lock their evolution path. For example, you can nickname a Pikachu either Raichu or Alolan. "
      },
      {
        "header": "Speed Up",
        "text": "Nickname your starter (Catch #1) \"TurboMode\""
      },
      {
        "header": "Free Shop",
        "text": "Nickname your starter (Catch #1) \"AdminMode\""
      },
      {
        "header": "Create a Pokemon",
        "text": "Nickname any Pokemon \"Cheat#\" to release the nicknamed Pokemon and generate a new one. For example Cheat1 would create a Bulbasaur and Cheat359 would create an Absol. A pop-up will ask you which form you desire."
      }
    ]
  },
  {
    "id": "About",
    "title": "About PokeProf",
    "sections": [
      {
        "header": "Fan Project",
        "text": "PokeProf is a free, non-commercial fan project. It is not affiliated with, endorsed by or connected to Nintendo, Game Freak, Creatures or The Pokémon Company. Pokémon and its characters belong to their owners."
      },
      {
        "header": "Privacy and Support",
        "text": "What cloud save stores, how to delete it and how to get help: <a href=\"privacy.html\" target=\"_blank\" rel=\"noopener\" style=\"color:var(--accent-light);\">Privacy and support</a>."
      }
    ]
  }
];

// Invite set to never expire (checked Dec 29, 2026). Used by What's New and the Info menu.
const DISCORD_URL = "https://discord.gg/xhjmHmxDZd";

// Shown once after an update and under Info > What's New. Same wording as the Discord patch notes.
const WHATS_NEW = [
  {
    "version": "0.60",
    "items": [
      "Gyms now have trainers to beat before the leader",
      "You can now pick the moves yourself in watched battles (optional)",
      "New battle screen with your whole team's health",
      "The game now opens without internet, after opening it online once",
      "Map: each aide now has a colored pin and a button to find them",
      "You can now choose how many TMs to use on a new move",
      "Forms you haven't seen showing in Your Pokédex, fixed",
      "Double friendship from time away with two aides, fixed"
    ]
  },
  {
    "version": "0.59",
    "items": [
      "Dungeons now follow the games' real paths, floor by floor",
      "Safari Zone Gate added in Hoenn, and four more places now heal",
      "Map: legend, region names, clearer shop and healing markers, closer zoom",
      "Mission buttons moved to the top of the trainer card, with bigger sprites",
      "Regional forms now show the right sprite and type in gym battles",
      "Long offline breaks now catch up on more encounters and save right away",
      "New locations not showing after an update, fixed"
    ]
  },
  {
    "version": "0.58",
    "items": [
      "Hoenn added as a region",
      "New items added: HM Dive, Go-Goggles, Magma Emblem, Hoenn Safari Pass",
      "Travel times adjusted throughout all regions",
      "New map design",
      "Bell Tower now has three floors"
    ]
  },
  {
    "version": "0.57.2",
    "items": [
      "Home Screen app: top and bottom spacing can now be adjusted in Info → Display"
    ]
  },
  {
    "version": "0.57.1",
    "items": [
      "Home Screen app: blur at the top and cut-off at the bottom, fixed",
      "Custom colors now save with your game and carry over to other devices"
    ]
  },
  {
    "version": "0.57",
    "items": [
      "PokeProf can now be added to your Home Screen as an app. Info > Save & Cloud shows how to bring your save over",
      "A save that failed to load could be replaced by a new game, fixed",
      "Signing in to cloud save now asks before replacing a save",
      "Items can now be sold at any shop for half price, except TMs",
      "Objectives now show your progress",
      "Living Dex now shows shiny sprites when ✨ is selected",
      "Radio and swarm Pokémon in Johto now only appear in 1-2 locations each",
      "Dudunsparce's Three-Segment form added",
      "Map labels are bigger and locked paths now show a lock",
      "Discord link added to the Info menu"
    ]
  }
];
