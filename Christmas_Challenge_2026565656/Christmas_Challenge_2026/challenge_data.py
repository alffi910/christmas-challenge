"""Curated seed data for all 10 Christmas Challenge 2026 games, avatars, and achievements."""

AVATARS = [
    {"id": "crown-elf", "name": "Royal Elf", "badge": "🧝", "bg": "linear-gradient(135deg, #063B2D, #136B52)"},
    {"id": "santa-knight", "name": "Santa Knight", "badge": "🎅", "bg": "linear-gradient(135deg, #7B1320, #C62836)"},
    {"id": "snow-queen", "name": "Frost Monarch", "badge": "❄️", "bg": "linear-gradient(135deg, #0C3554, #1B6CA8)"},
    {"id": "golden-deer", "name": "Golden Stag", "badge": "🦌", "bg": "linear-gradient(135deg, #5C3D0C, #C28A20)"},
    {"id": "ginger-champ", "name": "Gingerbread Ace", "badge": "🍪", "bg": "linear-gradient(135deg, #5A2810, #A45124)"},
    {"id": "star-angel", "name": "Starlight Sage", "badge": "🌟", "bg": "linear-gradient(135deg, #3A1647, #7E2F76)"},
]

ACHIEVEMENTS = [
    {
        "slug": "first_spark",
        "title": "First Snowfall",
        "description": "Complete your very first Christmas Challenge.",
        "icon": "snowflake",
        "tier": "bronze",
    },
    {
        "slug": "halfway_hero",
        "title": "Sleigh Navigator",
        "description": "Complete at least half of all official Christmas challenges.",
        "icon": "sleigh",
        "tier": "silver",
    },
    {
        "slug": "perfectionist",
        "title": "Golden Perfection",
        "description": "Achieve the maximum score on any challenge.",
        "icon": "star",
        "tier": "gold",
    },
    {
        "slug": "arcade_ace",
        "title": "North Pole Gamer",
        "description": "Complete at least 3 interactive puzzle or arcade games.",
        "icon": "gamepad",
        "tier": "silver",
    },
    {
        "slug": "xp_legend",
        "title": "500 XP Club",
        "description": "Accumulate 500 or more total XP across the arena.",
        "icon": "trophy",
        "tier": "gold",
    },
    {
        "slug": "grand_finisher",
        "title": "Master of All Challenges",
        "description": "Conquer every official Christmas Challenge 2026 event.",
        "icon": "crown",
        "tier": "platinum",
    },
]

FUN_MESSAGES = [
    {"threshold": 0, "text": "Your brain needs Christmas coffee — pick a challenge and warm up!"},
    {"threshold": 100, "text": "Santa is watching your driving — keep climbing the snowy leaderboard!"},
    {"threshold": 300, "text": "Detective and cinema instincts detected — you're heating up the North Pole!"},
    {"threshold": 700, "text": "Even Rudolph couldn't catch you — unstoppable holiday momentum!"},
    {"threshold": 1150, "text": "Legendary master unlocked! The Christmas Cake is practically yours!"},
]

CHALLENGES_SEED = [
    {
        "slug": "santas-trivia-sleigh",
        "order_index": 1,
        "title": "Santa's Trivia Sleigh",
        "category": "Festive Quiz",
        "arena_zone": "quiz",
        "is_official": 1,
        "game_type": "quiz",
        "short_desc": "Test your knowledge of timeless Christmas traditions, winter folklore, and global holiday celebrations.",
        "max_points": 100,
        "icon": "sleigh",
        "gradient": "linear-gradient(135deg, #6E101C 0%, #C62836 100%)",
        "accent": "#FF8C94",
        "questions": [
            {
                "prompt": "Which country is credited with starting the tradition of putting up a decorated Christmas tree in the 16th century?",
                "option_a": "Germany",
                "option_b": "Norway",
                "option_c": "Switzerland",
                "option_d": "Austria",
                "correct_option": "A",
                "explanation": "16th-century devout Christians in Germany brought decorated evergreen trees into their homes.",
            },
            {
                "prompt": "In the classic song 'The Twelve Days of Christmas', what is given on the seventh day?",
                "option_a": "Seven maids a-milking",
                "option_b": "Seven swans a-swimming",
                "option_c": "Seven golden rings",
                "option_d": "Seven pipers piping",
                "correct_option": "B",
                "explanation": "Seven swans a-swimming appear on day seven.",
            },
            {
                "prompt": "Which festive plant is native to Mexico and famously known as the 'Christmas Flower'?",
                "option_a": "Mistletoe",
                "option_b": "Amaryllis",
                "option_c": "Poinsettia",
                "option_d": "Winter Holly",
                "correct_option": "C",
                "explanation": "Poinsettias (Nochebuena) are native to Mexico and bloom brilliantly in December.",
            },
            {
                "prompt": "How many reindeer pull Santa's sleigh in the original 1823 poem 'A Visit from St. Nicholas' (before Rudolph)?",
                "option_a": "6",
                "option_b": "8",
                "option_c": "9",
                "option_d": "10",
                "correct_option": "B",
                "explanation": "Dasher, Dancer, Prancer, Vixen, Comet, Cupid, Donner, and Blitzen make 8.",
            },
            {
                "prompt": "Which Christmas song holds the record as the best-selling physical single of all time?",
                "option_a": "Jingle Bell Rock",
                "option_b": "Last Christmas",
                "option_c": "White Christmas by Bing Crosby",
                "option_d": "All I Want for Christmas Is You",
                "correct_option": "C",
                "explanation": "Bing Crosby's 'White Christmas' (1942) remains the best-selling physical single in history.",
            },
            {
                "prompt": "What are the traditional colors of the candy cane meant to symbolize in popular holiday lore?",
                "option_a": "Mint and Frost",
                "option_b": "Winter berries and snow",
                "option_c": "Purity and sacrifice",
                "option_d": "Gold and evergreen",
                "correct_option": "C",
                "explanation": "White represents purity and red stripes symbolize love and sacrifice.",
            },
            {
                "prompt": "In which ocean is Christmas Island, an Australian territory famous for its red crab migration, located?",
                "option_a": "Pacific Ocean",
                "option_b": "Atlantic Ocean",
                "option_c": "Indian Ocean",
                "option_d": "Southern Ocean",
                "correct_option": "C",
                "explanation": "Christmas Island lies in the Indian Ocean south of Java.",
            },
            {
                "prompt": "What sweet baked Italian Christmas bread is studded with candied citrus and raisins?",
                "option_a": "Brioche",
                "option_b": "Panettone",
                "option_c": "Stollen",
                "option_d": "Babka",
                "correct_option": "B",
                "explanation": "Panettone originates from Milan and is an iconic Italian Christmas loaf.",
            },
            {
                "prompt": "Which festive ballet by Pyotr Ilyich Tchaikovsky features the Sugar Plum Fairy?",
                "option_a": "Swan Lake",
                "option_b": "The Sleeping Beauty",
                "option_c": "The Nutcracker",
                "option_d": "Giselle",
                "correct_option": "C",
                "explanation": "The Nutcracker (1892) is the quintessential Christmas ballet.",
            },
            {
                "prompt": "Which reindeer shares a name with the Roman god of love?",
                "option_a": "Comet",
                "option_b": "Cupid",
                "option_c": "Vixen",
                "option_d": "Prancer",
                "correct_option": "B",
                "explanation": "Cupid is one of Santa's eight original reindeer.",
            },
        ],
    },
    {
        "slug": "mollywood-christmas",
        "order_index": 2,
        "title": "Mollywood Christmas Box Office",
        "category": "Malayalam Cinema",
        "arena_zone": "cinema",
        "is_official": 1,
        "game_type": "quiz",
        "short_desc": "Iconic Malayalam cinema trivia, unforgettable festive blockbusters, legendary dialogues, and music.",
        "max_points": 100,
        "icon": "clapperboard",
        "gradient": "linear-gradient(135deg, #043225 0%, #0F6B50 100%)",
        "accent": "#6CE5B1",
        "questions": [
            {
                "prompt": "Which 2021 Malayalam superhero film directed by Basil Joseph became a massive Christmas-season streaming sensation?",
                "option_a": "Minnal Murali",
                "option_b": "Thallumaala",
                "option_c": "Romancham",
                "option_d": "Aavesham",
                "correct_option": "A",
                "explanation": "Minnal Murali premiered in December 2021 and became a festive blockbuster.",
            },
            {
                "prompt": "Which iconic Mohanlal-Jeethu Joseph thriller released in December 2013 shattered Malayalam box-office records?",
                "option_a": "Lucifer",
                "option_b": "Drishyam",
                "option_c": "Pulimurugan",
                "option_d": "Oppam",
                "correct_option": "B",
                "explanation": "Drishyam released on 19 December 2013 and became an all-time classic.",
            },
            {
                "prompt": "In the 2015 film 'Charlie', who played the free-spirited title character?",
                "option_a": "Fahadh Faasil",
                "option_b": "Nivin Pauly",
                "option_c": "Dulquer Salmaan",
                "option_d": "Prithviraj Sukumaran",
                "correct_option": "C",
                "explanation": "Dulquer Salmaan won the Kerala State Film Award for his role as Charlie (released Dec 2015).",
            },
            {
                "prompt": "Which classic 1991 Mohanlal-Sreenivasan comedy features the unforgettable characters Dasan and Vijayan in their third outing?",
                "option_a": "Nadodikkattu",
                "option_b": "Pattanapravesham",
                "option_c": "Akkare Akkare Akkare",
                "option_d": "Kilukkam",
                "correct_option": "C",
                "explanation": "Akkare Akkare Akkare completed the legendary Dasan-Vijayan trilogy.",
            },
            {
                "prompt": "Which festive Malayalam hit song 'Entammede Jimikki Kammal' comes from which Mohanlal-Lal Jose film?",
                "option_a": "Velipadinte Pusthakam",
                "option_b": "Odiyan",
                "option_c": "Bro Daddy",
                "option_d": "Munthirivallikal Thalirkkumbol",
                "correct_option": "A",
                "explanation": "Velipadinte Pusthakam featured the viral track 'Jimikki Kammal'.",
            },
            {
                "prompt": "Which beloved 2015 Malayalam coming-of-age film directed by Alphonse Puthren stars Nivin Pauly as George David?",
                "option_a": "Bangalore Days",
                "option_b": "Premam",
                "option_c": "Ohm Shanthi Oshaana",
                "option_d": "Action Hero Biju",
                "correct_option": "B",
                "explanation": "Premam became a cultural phenomenon across Kerala and beyond.",
            },
            {
                "prompt": "Which Malayalam comedy-drama directed by Chidambaram became an all-time highest-grossing Mollywood hit in 2024?",
                "option_a": "Manjummel Boys",
                "option_b": "Aadujeevitham",
                "option_c": "Premalu",
                "option_d": "Bramayugam",
                "correct_option": "A",
                "explanation": "Manjummel Boys broke box-office records worldwide in 2024.",
            },
            {
                "prompt": "Who composed the unforgettable soundtrack for the Malayalam classic 'Manichitrathazhu'?",
                "option_a": "Vidyasagar",
                "option_b": "M.G. Radhakrishnan",
                "option_c": "Ouseppachan",
                "option_d": "Raveendran",
                "correct_option": "B",
                "explanation": "M.G. Radhakrishnan composed the iconic songs (with Johnson scoring the background).",
            },
            {
                "prompt": "In 'Kumbalangi Nights' (2019), who portrayed the memorable antagonist Shammi?",
                "option_a": "Soubin Shahir",
                "option_b": "Shane Nigam",
                "option_c": "Fahadh Faasil",
                "option_d": "Sreenath Bhasi",
                "correct_option": "C",
                "explanation": "Fahadh Faasil delivered a chillingly iconic performance as Shammi.",
            },
            {
                "prompt": "Which 2014 Anjali Menon blockbuster follows cousins Divya, Kuttan, and Aju in Bengaluru?",
                "option_a": "Ustad Hotel",
                "option_b": "Bangalore Days",
                "option_c": "Koode",
                "option_d": "Wonder Women",
                "correct_option": "B",
                "explanation": "Bangalore Days celebrated friendship, family, and new beginnings.",
            },
        ],
    },
    {
        "slug": "frostbite-memory",
        "order_index": 3,
        "title": "Frostbite Memory Match",
        "category": "Memory Bonus",
        "arena_zone": "quiz",
        "is_official": 0,
        "game_type": "memory",
        "short_desc": "Flip enchanted snow tiles to match all 8 festive pairs with as few moves and seconds as possible.",
        "max_points": 100,
        "icon": "cards",
        "gradient": "linear-gradient(135deg, #0B2B46 0%, #175C88 100%)",
        "accent": "#7DD3FC",
        "questions": [],
    },
    {
        "slug": "north-pole-riddles",
        "order_index": 4,
        "title": "North Pole Riddle Vault",
        "category": "Riddle Arena",
        "arena_zone": "quiz",
        "is_official": 1,
        "game_type": "riddles",
        "short_desc": "Unlock 10 clever holiday riddles guarded by Santa's master elves. Accuracy and speed earn full XP.",
        "max_points": 100,
        "icon": "lantern",
        "gradient": "linear-gradient(135deg, #3C1444 0%, #7D2563 100%)",
        "accent": "#F497DA",
        "questions": [
            {
                "prompt": "I fall from the sky without wings, dress every pine tree in white, yet vanish the moment the sun warms my back. What am I?",
                "option_a": "Frost",
                "option_b": "Snow",
                "option_c": "Rain",
                "option_d": "Starlight",
                "correct_option": "B",
                "explanation": "Snow falls without wings and blankets the trees.",
            },
            {
                "prompt": "You open me on December mornings, I hold no locks yet hide sweet surprises behind numbered doors. What am I?",
                "option_a": "Advent Calendar",
                "option_b": "Stocking",
                "option_c": "Gift Wrap",
                "option_d": "Fireplace",
                "correct_option": "A",
                "explanation": "An Advent Calendar counts down December days with hidden treats.",
            },
            {
                "prompt": "I have no eyes, yet I wear a carrot nose; I love the freezing wind, and a warm hearth is my greatest foe. Who am I?",
                "option_a": "Reindeer",
                "option_b": "Nutcracker",
                "option_c": "Snowman",
                "option_d": "Penguin",
                "correct_option": "C",
                "explanation": "A Snowman wears a carrot nose and melts near warmth.",
            },
            {
                "prompt": "I travel the whole world in a single night while staying tethered to a team of antlers. What am I?",
                "option_a": "A Star",
                "option_b": "Santa's Sleigh",
                "option_c": "A Garland",
                "option_d": "A Chimney",
                "correct_option": "B",
                "explanation": "Santa's Sleigh flies behind the reindeer team.",
            },
            {
                "prompt": "Always hanging in a pair or row, I begin empty on Christmas Eve and wake up stuffed by dawn. What am I?",
                "option_a": "Christmas Stocking",
                "option_b": "Mitten",
                "option_c": "Candy Cane",
                "option_d": "Ornament",
                "correct_option": "A",
                "explanation": "Christmas stockings are hung by the chimney with care.",
            },
            {
                "prompt": "I wear a coat of green all winter long, hold twinkling stars inside your home, yet have no roots left in the snow. What am I?",
                "option_a": "Wreath",
                "option_b": "Christmas Tree",
                "option_c": "Holly Bush",
                "option_d": "Ivy Vine",
                "correct_option": "B",
                "explanation": "A cut Christmas tree stands indoors dressed in lights and ornaments.",
            },
            {
                "prompt": "I have sweet red-and-white stripes, a hook like a shepherd's staff, and melt away when you savor me. What am I?",
                "option_a": "Peppermint Stick",
                "option_b": "Candy Cane",
                "option_c": "Lollipop",
                "option_d": "Marshmallow",
                "correct_option": "B",
                "explanation": "A candy cane is hook-shaped with red and white stripes.",
            },
            {
                "prompt": "I chime in silver melodies when shaken in the frost, calling carolers together on Christmas night. What am I?",
                "option_a": "Sleigh Bell",
                "option_b": "Trumpet",
                "option_c": "Whistle",
                "option_d": "Music Box",
                "correct_option": "A",
                "explanation": "Sleigh bells ring brightly in winter songs.",
            },
            {
                "prompt": "I am baked with ginger and spice, shaped like a cottage with frosting snow, yet nobody lives inside me. What am I?",
                "option_a": "Fruitcake",
                "option_b": "Gingerbread House",
                "option_c": "Sugar Cookie",
                "option_d": "Yule Log",
                "correct_option": "B",
                "explanation": "A gingerbread house is an edible festive cottage.",
            },
            {
                "prompt": "I shine above the highest bough, guiding the eyes upward without ever burning out in the winter wind. What am I?",
                "option_a": "Tree Topper Star",
                "option_b": "Fireplace Ember",
                "option_c": "Lantern",
                "option_d": "Candle",
                "correct_option": "A",
                "explanation": "The star atop the Christmas tree gleams over the branches.",
            },
        ],
    },
    {
        "slug": "reindeer-cipher",
        "order_index": 5,
        "title": "Reindeer Number Cipher",
        "category": "Logic Quiz",
        "arena_zone": "quiz",
        "is_official": 1,
        "game_type": "cipher",
        "short_desc": "Crack Santa's 4-stage sleigh vault by deducing the missing numbers in each winter mathematical sequence.",
        "max_points": 100,
        "icon": "lock",
        "gradient": "linear-gradient(135deg, #4F3108 0%, #9B6414 100%)",
        "accent": "#F5C451",
        "questions": [],
    },
    {
        "slug": "elf-word-scramble",
        "order_index": 6,
        "title": "Elf Workshop Word Scramble",
        "category": "Word Quiz",
        "arena_zone": "quiz",
        "is_official": 1,
        "game_type": "scramble",
        "short_desc": "The elves spilled the alphabet crates! Unscramble 5 festive holiday words before the workshop bell rings.",
        "max_points": 100,
        "icon": "scroll",
        "gradient": "linear-gradient(135deg, #083D2E 0%, #237451 100%)",
        "accent": "#86EFAC",
        "questions": [],
    },
    {
        "slug": "snowflake-catcher",
        "order_index": 7,
        "title": "Snowflake Catcher Blitz",
        "category": "Arcade Bonus",
        "arena_zone": "arcade",
        "is_official": 0,
        "game_type": "catcher",
        "short_desc": "Slide Santa's golden sleigh across the snowy sky! Catch stars & gifts while dodging falling coal for 25 seconds.",
        "max_points": 100,
        "icon": "snowflake",
        "gradient": "linear-gradient(135deg, #08363C 0%, #16727A 100%)",
        "accent": "#67E8F9",
        "questions": [],
    },
    {
        "slug": "jingle-bell-sequence",
        "order_index": 8,
        "title": "Jingle Bell Sequence",
        "category": "Music Bonus",
        "arena_zone": "quiz",
        "is_official": 0,
        "game_type": "sequence",
        "short_desc": "Watch and hear the glowing Christmas ornaments chime, then repeat the escalating melody across 5 rounds.",
        "max_points": 100,
        "icon": "bells",
        "gradient": "linear-gradient(135deg, #63122A 0%, #B32B4F 100%)",
        "accent": "#FDA4AF",
        "questions": [],
    },
    {
        "slug": "starlight-tree-grid",
        "order_index": 9,
        "title": "Starlight Tree Decorator",
        "category": "Strategy Bonus",
        "arena_zone": "quiz",
        "is_official": 0,
        "game_type": "lights",
        "short_desc": "Illuminate every ornament on the 3x3 festive star grids! Each tap toggles an ornament and its neighbors.",
        "max_points": 100,
        "icon": "tree",
        "gradient": "linear-gradient(135deg, #1B3B1E 0%, #4B7028 100%)",
        "accent": "#BEF264",
        "questions": [],
    },
    {
        "slug": "golden-cake-finale",
        "order_index": 10,
        "title": "The Golden Cake Finale",
        "category": "Grand Championship",
        "arena_zone": "quiz",
        "is_official": 1,
        "game_type": "quiz",
        "short_desc": "The ultimate 100-XP Championship round combining winter science, global culture, logic, and cinema lore.",
        "max_points": 100,
        "icon": "cake",
        "gradient": "linear-gradient(135deg, #3A2705 0%, #8F6412 100%)",
        "accent": "#FDE047",
        "questions": [
            {
                "prompt": "Why does every natural snowflake typically form with six-fold (hexagonal) symmetry?",
                "option_a": "Wind currents spin them at 60 degrees",
                "option_b": "The hydrogen bonding geometry of frozen water molecules",
                "option_c": "Atmospheric pressure at cloud altitude",
                "option_d": "Earth's magnetic field alignment",
                "correct_option": "B",
                "explanation": "Water molecules bond in a hexagonal crystal lattice when freezing.",
            },
            {
                "prompt": "In classic Christmas cake baking, what is the traditional purpose of soaking dried fruits in spiced syrup or spirit weeks in advance?",
                "option_a": "To turn the cake bright green",
                "option_b": "Deep flavor infusion, moisture retention, and natural preservation",
                "option_c": "To replace baking powder completely",
                "option_d": "To make the frosting harden faster",
                "correct_option": "B",
                "explanation": "Macerating dried fruit creates rich aroma, tender moisture, and longevity.",
            },
            {
                "prompt": "Which astronomical event occurs around December 21–22 in the Northern Hemisphere, marking the shortest day of the year?",
                "option_a": "Vernal Equinox",
                "option_b": "Perihelion",
                "option_c": "Winter Solstice",
                "option_d": "Lunar Apogee",
                "correct_option": "C",
                "explanation": "The Winter Solstice brings the longest night and shortest day in the Northern Hemisphere.",
            },
            {
                "prompt": "If Santa visits 36 houses every 4 minutes, how many houses does he visit in 20 minutes at the exact same pace?",
                "option_a": "144",
                "option_b": "160",
                "option_c": "180",
                "option_d": "200",
                "correct_option": "C",
                "explanation": "36 / 4 = 9 houses per minute; 9 * 20 = 180 houses.",
            },
            {
                "prompt": "In the famous 1843 novella 'A Christmas Carol' by Charles Dickens, who is the very first ghost to visit Ebenezer Scrooge?",
                "option_a": "Ghost of Christmas Past",
                "option_b": "Jacob Marley",
                "option_c": "Ghost of Christmas Present",
                "option_d": "Tiny Tim",
                "correct_option": "B",
                "explanation": "Jacob Marley's chained ghost appears first to warn Scrooge before the three spirits.",
            },
            {
                "prompt": "What spice gives traditional Christmas plum cake and gingerbread their signature warm aroma alongside cinnamon?",
                "option_a": "Nutmeg & Cloves",
                "option_b": "Paprika",
                "option_c": "Turmeric",
                "option_d": "Oregano",
                "correct_option": "A",
                "explanation": "Warm baking spices like nutmeg, cloves, and allspice define classic holiday cakes.",
            },
            {
                "prompt": "Which planet shines brightly as the 'Evening Star' in many winter night skies and is second from the Sun?",
                "option_a": "Mars",
                "option_b": "Jupiter",
                "option_c": "Venus",
                "option_d": "Saturn",
                "correct_option": "C",
                "explanation": "Venus is the brightest planet visible from Earth after the Moon.",
            },
            {
                "prompt": "If 5 elves wrap 5 gifts in 5 minutes, how many minutes does it take 100 elves to wrap 100 gifts?",
                "option_a": "100 minutes",
                "option_b": "20 minutes",
                "option_c": "5 minutes",
                "option_d": "1 minute",
                "correct_option": "C",
                "explanation": "Each elf wraps 1 gift in 5 minutes, so 100 elves wrap 100 gifts in 5 minutes.",
            },
            {
                "prompt": "Which atmospheric phenomenon paints emerald and crimson curtains across polar winter skies?",
                "option_a": "Aurora Borealis",
                "option_b": "Refraction Halo",
                "option_c": "Trade Winds",
                "option_d": "Jet Stream",
                "correct_option": "A",
                "explanation": "The Aurora Borealis (Northern Lights) lights up polar winter nights.",
            },
            {
                "prompt": "Which festive dessert is shaped like a wooden log and traditionally coated in chocolate ganache?",
                "option_a": "Pavlova",
                "option_b": "Bûche de Noël (Yule Log)",
                "option_c": "Baklava",
                "option_d": "Tiramisu",
                "correct_option": "B",
                "explanation": "Bûche de Noël is the classic French Christmas sponge cake shaped like a Yule log.",
            },
        ],
    },
    # =========================================================================
    # NEW CHRISTMAS ARCADE ZONE (3 Official 100-pt Challenges = 300 pts)
    # =========================================================================
    {
        "slug": "christmas-hill-rider",
        "order_index": 11,
        "title": "Christmas Hill Rider",
        "category": "Arcade Racing",
        "arena_zone": "arcade",
        "is_official": 1,
        "game_type": "hill_rider",
        "short_desc": "Drive Santa's 4x4 Sleigh-Buggy across snowy hills! Collect gifts, coins & fuel, dodge ice bumps, and reach the 1,200m finish arch.",
        "max_points": 100,
        "icon": "sleigh",
        "gradient": "linear-gradient(135deg, #6B111C 0%, #B91C1C 100%)",
        "accent": "#F5C451",
        "config": {"target_distance": 1200, "fuel_drain": 4.2, "gravity": 0.42},
        "questions": [],
    },
    {
        "slug": "santa-jump",
        "order_index": 12,
        "title": "Santa Jump",
        "category": "Arcade Runner",
        "arena_zone": "arcade",
        "is_official": 1,
        "game_type": "santa_jump",
        "short_desc": "Sprint across snowy rooftops! Leap and double-jump over chimneys & icicles while grabbing stars and wrapped gifts.",
        "max_points": 100,
        "icon": "snowflake",
        "gradient": "linear-gradient(135deg, #073B30 0%, #0E745B 100%)",
        "accent": "#67E8F9",
        "config": {"target_distance": 900, "base_speed": 5.2},
        "questions": [],
    },
    {
        "slug": "gift-breaker",
        "order_index": 13,
        "title": "Christmas Gift Breaker",
        "category": "Arcade Breaker",
        "arena_zone": "arcade",
        "is_official": 1,
        "game_type": "gift_breaker",
        "short_desc": "Bounce the Golden Snowball off Santa's paddle to unwrap 3 festive levels of Christmas gift bricks!",
        "max_points": 100,
        "icon": "cards",
        "gradient": "linear-gradient(135deg, #1E293B 0%, #0F4C5C 100%)",
        "accent": "#FDE047",
        "config": {"lives": 3, "ball_speed": 4.6},
        "questions": [],
    },
    # =========================================================================
    # NEW MALAYALAM CINEMA ZONE (1 Official + 3 Bonus Games — 100% Mollywood)
    # =========================================================================
    {
        "slug": "guess-malayalam-actor",
        "order_index": 14,
        "title": "Guess the Malayalam Actor",
        "category": "Malayalam Cinema",
        "arena_zone": "cinema",
        "is_official": 1,
        "game_type": "cinema_actor",
        "short_desc": "Identify 10 iconic Malayalam cinema actors from their portrait cards & clues before the countdown expires.",
        "max_points": 100,
        "icon": "clapperboard",
        "gradient": "linear-gradient(135deg, #4A1221 0%, #9F1239 100%)",
        "accent": "#FDA4AF",
        "config": {"seconds_per_q": 20},
        "questions": [],
    },
    {
        "slug": "guess-malayalam-movie",
        "order_index": 15,
        "title": "Guess the Malayalam Movie",
        "category": "Cinema Bonus",
        "arena_zone": "cinema",
        "is_official": 0,
        "game_type": "cinema_movie",
        "short_desc": "Spot classic & modern Malayalam films from movie stills and poster cards in a timed Mollywood showdown.",
        "max_points": 100,
        "icon": "clapperboard",
        "gradient": "linear-gradient(135deg, #063B2D 0%, #115E59 100%)",
        "accent": "#5EEAD4",
        "config": {"seconds_per_q": 20},
        "questions": [],
    },
    {
        "slug": "guess-movie-scene",
        "order_index": 16,
        "title": "Guess the Movie Scene",
        "category": "Cinema Bonus",
        "arena_zone": "cinema",
        "is_official": 0,
        "game_type": "cinema_scene",
        "short_desc": "Watch the scene clip or authorized Mollywood video embed (with limited replays) and name the Malayalam film!",
        "max_points": 100,
        "icon": "lantern",
        "gradient": "linear-gradient(135deg, #3B1542 0%, #701A75 100%)",
        "accent": "#F0ABFC",
        "config": {"seconds_per_q": 25, "max_replays": 2},
        "questions": [],
    },
    {
        "slug": "blur-movie-poster",
        "order_index": 17,
        "title": "Blur the Movie Poster",
        "category": "Cinema Bonus",
        "arena_zone": "cinema",
        "is_official": 0,
        "game_type": "cinema_blur",
        "difficulty": "Medium",
        "short_desc": "The Malayalam movie poster starts heavily blurred and clears every second — buzz in early for maximum points!",
        "max_points": 100,
        "icon": "scroll",
        "gradient": "linear-gradient(135deg, #4F3108 0%, #B45309 100%)",
        "accent": "#FCD34D",
        "config": {"seconds_per_q": 20},
        "questions": [],
    },
    # -----------------------------------------------------------------------
    # 5 NEW HARD & FUNNY OFFICIAL CHALLENGES (Games 11-15 -> 1,500 Max XP)
    # -----------------------------------------------------------------------
    {
        "slug": "santas-crime-investigation",
        "order_index": 18,
        "title": "Santa's Crime Investigation",
        "category": "Detective Mystery",
        "arena_zone": "quiz",
        "is_official": 1,
        "game_type": "detective",
        "difficulty": "Hard",
        "short_desc": "Santa's gifts vanished! Inspect forensic evidence, interrogate hilariously suspicious North Pole residents, cross out the innocent, and indict the true culprit.",
        "max_points": 100,
        "icon": "lantern",
        "gradient": "linear-gradient(135deg, #1E1B4B 0%, #7C1D3A 100%)",
        "accent": "#FDE68A",
        "config": {"cases_per_run": 2, "wrong_accusation_penalty": 15},
        "questions": [],
    },
    {
        "slug": "dont-trust-your-brain",
        "order_index": 19,
        "title": "Don't Trust Your Brain",
        "category": "Tricky Questions",
        "arena_zone": "quiz",
        "is_official": 1,
        "game_type": "trick_quiz",
        "difficulty": "Very Hard",
        "short_desc": "Outsmart psychological traps, cunning wordplay, and ticking countdown timers — fair answers with brutally funny roasts when your instincts misfire!",
        "max_points": 100,
        "icon": "cards",
        "gradient": "linear-gradient(135deg, #5B122A 0%, #B91C1C 100%)",
        "accent": "#FCA5A5",
        "config": {"questions_per_run": 8, "default_seconds": 13},
        "questions": [],
    },
    {
        "slug": "crack-santas-secret-code",
        "order_index": 20,
        "title": "Crack Santa's Secret Code",
        "category": "Code Breaking",
        "arena_zone": "quiz",
        "is_official": 1,
        "game_type": "secret_code",
        "difficulty": "Hard",
        "short_desc": "Decode North Pole symbol equations, mischievous number sequences, Caesar shifts, and vault substitution keys across progressive stages.",
        "max_points": 100,
        "icon": "lock",
        "gradient": "linear-gradient(135deg, #063B2D 0%, #0F766E 100%)",
        "accent": "#5EEAD4",
        "config": {"stages_per_run": 4, "max_hints": 3, "hint_penalty": 5},
        "questions": [],
    },
    {
        "slug": "escape-christmas-room",
        "order_index": 21,
        "title": "Escape the Christmas Room",
        "category": "Escape Adventure",
        "arena_zone": "quiz",
        "is_official": 1,
        "game_type": "escape_room",
        "difficulty": "Very Hard",
        "short_desc": "Trapped in Santa's workshop! Click room objects, collect secret items into your inventory, endure grumpy elf commentary, and break through 3 locked stages.",
        "max_points": 100,
        "icon": "tree",
        "gradient": "linear-gradient(135deg, #3B2606 0%, #92400E 100%)",
        "accent": "#FCD34D",
        "config": {"max_hints": 3, "hint_penalty": 5},
        "questions": [],
    },
    {
        "slug": "santas-impossible-reflex",
        "order_index": 22,
        "title": "Santa's Impossible Reflex",
        "category": "Reflex Arcade",
        "arena_zone": "arcade",
        "is_official": 1,
        "game_type": "impossible_reflex",
        "difficulty": "Very Hard",
        "short_desc": "Dodge Stroop distractions, opposite-day traps, and escalating lightning commands with millisecond reaction & accuracy scoring.",
        "max_points": 100,
        "icon": "bells",
        "gradient": "linear-gradient(135deg, #0F2942 0%, #6D28D9 100%)",
        "accent": "#C4B5FD",
        "config": {"rounds": 16, "base_window_ms": 2200, "min_window_ms": 950},
        "questions": [],
    },
]


GAME_PUZZLES_SEED = [
    # =======================================================================
    # GAME 11: SANTA'S CRIME INVESTIGATION (4 Cases — 2 randomized per run)
    # =======================================================================
    {
        "game_slug": "santas-crime-investigation",
        "sort_order": 1,
        "title": "Case #1: The Great Candy Vault Heist",
        "difficulty": "Hard",
        "prompt": "400 peppermint canes and Santa's VIP Golden Truffles vanished from Vault B between 11:15 PM and 11:45 PM! Examine every clue and eliminate innocent suspects.",
        "payload": {
            "case_badge": "🍬 Vault B Heist",
            "difficulty_level": "Hard",
            "suspects": [
                {
                    "id": "barnaby",
                    "name": "Barnaby the Espresso Elf",
                    "avatar": "🧝",
                    "role": "Night Shift Wrapper",
                    "statement": "I drank six double-espressos and wrapped 900 socks in Bay 4 from 11:00 PM to midnight. My hands shook too much to steal anything!",
                    "interrogation_quote": "Look at my boots — size 4 elf slippers! Zero frosting on me, Scout's honor!"
                },
                {
                    "id": "comet",
                    "name": "Comet the Night Flyer",
                    "avatar": "🦌",
                    "role": "Lead Turbo Reindeer",
                    "statement": "I was practicing vertical roof landings in the blizzard until 11:50 PM. Ask Dasher, he clocked my hoofprints!",
                    "interrogation_quote": "Hooves can't twist a brass vault dial unless you want scratched antlers!"
                },
                {
                    "id": "frosty",
                    "name": "Frosty Jr. the Snowman",
                    "avatar": "⛄",
                    "role": "Door Security",
                    "statement": "I stood right outside Vault B until 11:20 PM, then waddled to the freezer because the vault heater was broken.",
                    "interrogation_quote": "Vault B was 28°C inside! I'd have turned into a sad puddle with a carrot floating in it!"
                },
                {
                    "id": "chef",
                    "name": "Chef Peppermint",
                    "avatar": "👨‍🍳",
                    "role": "Head Pastry Elf",
                    "statement": "Me? I left the bakery at 11:00 PM sharp to polish my rolling pin in my cabin. Never went near Vault B!",
                    "interrogation_quote": "Why is my apron pink? Uh... festive tomato soup? Definitely NOT crushed peppermint truffle dust!"
                }
            ],
            "clues": [
                {"id": "c1", "label": "Thermostat Log", "text": "Vault B's faulty radiator ran at 28°C from 11:10 PM to 11:55 PM. Any snow-based suspect would melt inside within 3 minutes."},
                {"id": "c2", "label": "Footprint Cast", "text": "Inside Vault B, snow slush left size-8 flat shoe prints — ruling out hoof prints and tiny size-4 slippers."},
                {"id": "c3", "label": "Security Keycard", "text": "A flour-dusted pastry rolling pin was found wedged inside Vault B's door latch at 11:32 PM."}
            ],
            "wrong_reactions": {
                "barnaby": "Barnaby spills espresso on your detective coat: 'I was literally wrapping neon socks on security camera in Bay 4!'",
                "comet": "Comet snorts snow at you: 'Wait, try dialing a tiny vault knob with hooves and tell me how that goes!'",
                "frosty": "Frosty Jr. points at the 28°C thermometer: 'Dude, do I look like soup to you?! Check the clues!'"
            }
        },
        "solution": {
            "answer": "chef",
            "confession": "Chef Peppermint surrenders the truffle stash: 'Fine! I wanted to glaze the entire sleigh in peppermint caramel — can you blame an artist?!'"
        },
        "explanation": "28°C heat eliminates Frosty Jr., size-8 flat shoe prints eliminate Comet (hooves) and Barnaby (size-4 slippers), and a flour-dusted rolling pin seals Chef Peppermint's guilt."
    },
    {
        "game_slug": "santas-crime-investigation",
        "sort_order": 2,
        "title": "Case #2: Missing Starlight Sleigh Battery",
        "difficulty": "Hard",
        "prompt": "Santa's main Starlight Sleigh Battery disappeared at 2:00 AM! Only one suspect had access, motive, and left physical evidence behind.",
        "payload": {
            "case_badge": "🔋 Sleigh Garage",
            "difficulty_level": "Hard",
            "suspects": [
                {
                    "id": "tinsel",
                    "name": "Tinsel the Tinker",
                    "avatar": "🔧",
                    "role": "Gadget Mechanic",
                    "statement": "My workshop closed at 1:30 AM! Wait — no, I wasn't charging my giant motorized Snow-Surfboard in Garage 3!",
                    "interrogation_quote": "Those scorched rubber insulated glove marks? Must be from roasting marshmallows!"
                },
                {
                    "id": "blitzen",
                    "name": "Blitzen",
                    "avatar": "⚡",
                    "role": "Spark Reindeer",
                    "statement": "Everyone blames the electric reindeer! I was asleep in Barn 2 wearing my knitted ear-muffs.",
                    "interrogation_quote": "Why would I steal a heavy box battery when my antlers literally glow for free?!"
                },
                {
                    "id": "carl",
                    "name": "Intern Carl the Goblin",
                    "avatar": "🧌",
                    "role": "Holiday Exchange Intern",
                    "statement": "Look, I'm allergic to glitter and batteries. My garage badge only opens the Recycling Shed.",
                    "interrogation_quote": "I can't even lift 5 kilograms without pulling my imaginary hamstring!"
                },
                {
                    "id": "polly",
                    "name": "Captain Polly the Parrot",
                    "avatar": "🦜",
                    "role": "Mrs. Claus's Pet",
                    "statement": "SQUAWK! Battery heavy! Polly weighs 400 grams! Polly wants plum pudding!",
                    "interrogation_quote": "Polly did NOT lock a titanium crate! Polly lacks opposable thumbs, genius!"
                }
            ],
            "clues": [
                {"id": "c1", "label": "Weight Spec", "text": "The Starlight Battery weighs 38 kg — impossible for a 400g parrot or anyone unable to lift 5 kg."},
                {"id": "c2", "label": "Access Log", "text": "Garage 3 keypad opened at 2:04 AM with a Senior Mechanic Badge, leaving rubber glove insulation fibers on the terminal."},
                {"id": "c3", "label": "Barn Guard", "text": "Stable Master verified Blitzen stayed locked inside Barn 2 snoring loudly from 1:00 AM until dawn."}
            ],
            "wrong_reactions": {
                "blitzen": "Blitzen blinks sleepily: 'Even the Barn Guard heard my thunderous snores all night!'",
                "carl": "Intern Carl holds up his flimsy Recycling Badge: 'Wrong clearance AND I weigh less than that battery!'",
                "polly": "Polly squawks loudly: '400 GRAMS VS 38 KG! DO THE MATH, SHERLOCK!'"
            }
        },
        "solution": {
            "answer": "tinsel",
            "confession": "Tinsel sheepishly unplugs his 400-mph Snow-Surfboard: 'Okay okay! I just wanted to beat Rudolph on the glacier ramp!'"
        },
        "explanation": "38 kg weight eliminates Polly & Carl, Barn Guard's alibi clears Blitzen, and the Senior Mechanic Badge + rubber glove fibers point strictly to Tinsel the Tinker."
    },
    {
        "game_slug": "santas-crime-investigation",
        "sort_order": 3,
        "title": "Case #3: The Kidnapped Championship Cake",
        "difficulty": "Very Hard",
        "prompt": "Someone swiped the Grand Championship Christmas Cake from the Trophy Podium right after Midnight! Cross-check TWO contradictory alibis to unmask the thief.",
        "payload": {
            "case_badge": "🎂 Trophy Vault",
            "difficulty_level": "Very Hard",
            "suspects": [
                {
                    "id": "grumbles",
                    "name": "Uncle Grumbles",
                    "avatar": "🧙",
                    "role": "Chief Snow Shoveler",
                    "statement": "I don't even like raisins! Ask Dasher — he raced past me while I was salting Path C at 12:05 AM.",
                    "interrogation_quote": "Wait... wait, was it Dasher or Prancer? No, definitely Dasher on Path C!"
                },
                {
                    "id": "dasher",
                    "name": "Dasher",
                    "avatar": "🦌",
                    "role": "Sprint Champion",
                    "statement": "True! I dashed past Uncle Grumbles on Path C at 12:05 AM while delivering warm mittens.",
                    "interrogation_quote": "Look at my hoof tracker GPS — Path C confirmed!"
                },
                {
                    "id": "pip",
                    "name": "Glitter-Bomb Pip",
                    "avatar": "✨",
                    "role": "Confetti Engineer",
                    "statement": "I was fixing the stage confetti cannon upstairs from 11:55 PM to 12:15 AM. Gold foil fell everywhere!",
                    "interrogation_quote": "Hey, stage balcony cameras caught me dropping three glitter buckets on Mrs. Claus's hat!"
                },
                {
                    "id": "otto",
                    "name": "Sleigh Mechanic Otto",
                    "avatar": "🛠️",
                    "role": "Greasy Pit Chief",
                    "statement": "I stayed in Engine Bay 9 rebuilding Turbo Injector #4 all by myself from 11:50 PM to 12:30 AM.",
                    "interrogation_quote": "No witnesses, sure, but I hate frosting! Wait... this smudge on my wrench? Engine grease! Tastes suspiciously like buttercream..."
                }
            ],
            "clues": [
                {"id": "c1", "label": "Cross-Alibi Check", "text": "Uncle Grumbles and Dasher mutually confirm each other on Path C at 12:05 AM, backed by GPS hoof-trackers."},
                {"id": "c2", "label": "Balcony Cam", "text": "Balcony camera timestamps Glitter-Bomb Pip upstairs knocking a bucket onto Mrs. Claus's hat at 12:04 AM — Trophy Podium is downstairs."},
                {"id": "c3", "label": "Forensic Podium Scan", "text": "The cake stand shows dark axle oil fingerprints, and Turbo Injector #4 in Bay 9 was still stone cold (untouched all night)."}
            ],
            "wrong_reactions": {
                "grumbles": "Uncle Grumbles waves GPS logs: 'Dasher literally ran past me on Path C! Clear alibi!'",
                "dasher": "Dasher taps his GPS collar: 'My hoof-tracker proves I was outside on Path C!'",
                "pip": "Pip points at the balcony camera footage: 'Watch me drop glitter upstairs in 4K Ultra HD!'"
            }
        },
        "solution": {
            "answer": "otto",
            "confession": "Otto wipes buttercream off his crescent wrench: 'Mechanics burn 5,000 calories a shift! One slice accidentally became the whole cake!'"
        },
        "explanation": "Grumbles & Dasher share verified Path C GPS alibis, Pip is on balcony camera upstairs, and cold Engine Bay 9 + axle oil prints on the cake stand prove Otto lied."
    },
    {
        "game_slug": "santas-crime-investigation",
        "sort_order": 4,
        "title": "Case #4: Who Dyed Santa's Suit Neon Lime?",
        "difficulty": "Very Hard",
        "prompt": "Santa's classic red suit emerged from the Royal Laundry glowing NEON LIME GREEN! Only one culprit reached the Top Detergent Shelf AND had laundry key access.",
        "payload": {
            "case_badge": "🧥 Laundry Disaster",
            "difficulty_level": "Very Hard",
            "suspects": [
                {
                    "id": "holly",
                    "name": "Holly the Stylist",
                    "avatar": "🎀",
                    "role": "Costume Tailor",
                    "statement": "Neon lime?! Disgusting fashion crime! I'm only 110 cm tall — I need a ladder just to reach the dryer!",
                    "interrogation_quote": "Also my laundry card expired yesterday!"
                },
                {
                    "id": "prancer",
                    "name": "Prancer",
                    "avatar": "🦌",
                    "role": "Choreography Reindeer",
                    "statement": "I'm tall enough (185 cm), sure, but the Laundry Keypad requires a valid Staff RFID Swipe, and hooves don't hold badges!",
                    "interrogation_quote": "Check the RFID log — no reindeer badge was issued!"
                },
                {
                    "id": "nutmeg",
                    "name": "Nutmeg the Alchemist",
                    "avatar": "🧪",
                    "role": "Elf Potion Master",
                    "statement": "I accidentally invented Glowing Lime Glow-Stain while making aurora soup... I mean, I never entered the Laundry!",
                    "interrogation_quote": "Sure I'm 168 cm on stilts and have an All-Access RFID badge, but that bottle could be anyone's!"
                },
                {
                    "id": "sam",
                    "name": "Snow-Globe Sam",
                    "avatar": "🔮",
                    "role": "Souvenir Maker",
                    "statement": "I was mixing plastic snow outdoors in the Courtyard with 12 witnesses. My badge was stolen—no wait, I'm holding it right here!",
                    "interrogation_quote": "12 witnesses saw me freeze my thumbs off in the courtyard!"
                }
            ],
            "clues": [
                {"id": "c1", "label": "Top Shelf Reach", "text": "The spilled Neon Lime flask was stored on the 170 cm Top Shelf with NO step-ladder present — impossible for someone 110 cm tall."},
                {"id": "c2", "label": "RFID Badge Log", "text": "Laundry Room opened via a Human/Elf Staff RFID Badge at 3:12 AM (Reindeer don't hold Staff RFID cards)."},
                {"id": "c3", "label": "Courtyard Roll Call", "text": "Courtyard Duty Sheet confirms Snow-Globe Sam remained outdoors with 12 witnesses from 2:00 AM to 4:00 AM."}
            ],
            "wrong_reactions": {
                "holly": "Holly stands on tiptoes far below the shelf: 'How could I grab a 170 cm flask without a ladder, genius?!'",
                "prancer": "Prancer points to the RFID door reader: 'Zero reindeer badges exist in the system!'",
                "sam": "Sam brings in 12 frosty elves yelling 'SAM WAS WITH US OUTSIDE!'"
            }
        },
        "solution": {
            "answer": "nutmeg",
            "confession": "Nutmeg sighs, glowing faintly green: 'I wanted Santa visible from outer space on foggy nights!'"
        },
        "explanation": "170 cm height rules out Holly (110 cm), Staff RFID rules out Prancer, Courtyard alibi rules out Sam, leaving stilt-wearing Alchemist Nutmeg."
    },

    # =======================================================================
    # GAME 12: DON'T TRUST YOUR BRAIN (10 Tricky Timed Questions -> 8 drawn)
    # =======================================================================
    {
        "game_slug": "dont-trust-your-brain",
        "sort_order": 1,
        "title": "Trick #1: The Freezing Cabin",
        "difficulty": "Medium",
        "prompt": "Santa enters a freezing dark log cabin with ONLY ONE match in his pocket. Inside are an oil lamp, a fireplace stacked with wood, and a wax candle. Which should he light FIRST?",
        "payload": {
            "time_limit": 14,
            "options": {"A": "The oil lamp", "B": "The fireplace", "C": "The wax candle", "D": "The match"},
            "wrong_roasts": {
                "A": "Wait — how did you light the oil lamp using an UNLIT match?! Classic brain trap!",
                "B": "Good luck staring at cold firewood! You forgot to light the match first!",
                "C": "Romantic try, zero flame! Gotta strike the match before anything else burns!"
            }
        },
        "solution": {"answer": "D"},
        "explanation": "You must light THE MATCH before you can light the lamp, candle, or fireplace!"
    },
    {
        "game_slug": "dont-trust-your-brain",
        "sort_order": 2,
        "title": "Trick #2: Runaway Reindeer Math",
        "difficulty": "Medium",
        "prompt": "A North Pole trainer counts 17 reindeer in a snowy paddock. Suddenly a blizzard hits and ALL BUT 9 run away. How many reindeer are left?",
        "payload": {
            "time_limit": 13,
            "options": {"A": "8 reindeer", "B": "9 reindeer", "C": "17 reindeer", "D": "Zero — Santa flew them all"},
            "wrong_roasts": {
                "A": "Your brain blindly subtracted 17 - 9 = 8! Read 'ALL BUT 9' again!",
                "C": "Nope! Most ran away — read every single word carefully!",
                "D": "Cute guess, wrong math! 'All but 9' literally tells you 9 stayed!"
            }
        },
        "solution": {"answer": "B"},
        "explanation": "'All but 9 run away' means exactly 9 reindeer remained behind."
    },
    {
        "game_slug": "dont-trust-your-brain",
        "sort_order": 3,
        "title": "Trick #3: The Polar Express Wind",
        "difficulty": "Hard",
        "prompt": "A modern 100% electric North Pole train races dead South at 120 km/h while a fierce winter gale blows due East at 40 km/h. Which direction does the train's smoke blow?",
        "payload": {
            "time_limit": 13,
            "options": {"A": "North-East", "B": "South-East", "C": "North-West", "D": "Nowhere — electric trains don't blow smoke"},
            "wrong_roasts": {
                "A": "Nice physics vector calculation... except ELECTRIC trains don't have smoke stacks!",
                "B": "You did trigonometry on imaginary smoke! Electric trains produce ZERO smoke!",
                "C": "Boom! Your brain pictured a steam locomotive when the question clearly said ELECTRIC train!"
            }
        },
        "solution": {"answer": "D"},
        "explanation": "It's an electric train — there is no smoke to blow in any direction!"
    },
    {
        "game_slug": "dont-trust-your-brain",
        "sort_order": 4,
        "title": "Trick #4: Half & Half Arithmetic",
        "difficulty": "Hard",
        "prompt": "Think fast! Divide 30 by half (0.5), and then add 10. What exact number do you get?",
        "payload": {
            "time_limit": 13,
            "options": {"A": "25", "B": "70", "C": "20", "D": "45"},
            "wrong_roasts": {
                "A": "Aha!! You divided 30 BY TWO (15 + 10 = 25), NOT by HALF (0.5)!",
                "C": "Even Santa's calculator is giggling — dividing by 0.5 DOUBLES 30 to 60!",
                "D": "Nope! How many halves (0.5) fit inside 30? Sixty! Plus 10 = 70!"
            }
        },
        "solution": {"answer": "B"},
        "explanation": "Dividing 30 by 1/2 (0.5) gives 60, and 60 + 10 equals 70."
    },
    {
        "game_slug": "dont-trust-your-brain",
        "sort_order": 5,
        "title": "Trick #5: Calendar Trap",
        "difficulty": "Hard",
        "prompt": "Some months in 2026 have 31 days and some have 30 days. How many months in the year 2026 have 28 days?",
        "payload": {
            "time_limit": 12,
            "options": {"A": "1 (February only)", "B": "4 months", "C": "All 12 months", "D": "7 months"},
            "wrong_roasts": {
                "A": "Gotcha!! Does January NOT have a 28th day? Every single month has at least 28 days!",
                "B": "Wait — where did 4 come from?! Check any calendar: Jan 28, Mar 28, Dec 28... ALL 12!",
                "D": "Your brain mixed up 31-day months! Every single month reaches day 28!"
            }
        },
        "solution": {"answer": "C"},
        "explanation": "All 12 months of the year have at least 28 days."
    },
    {
        "game_slug": "dont-trust-your-brain",
        "sort_order": 6,
        "title": "Trick #6: Elf Assembly Line",
        "difficulty": "Hard",
        "prompt": "If 5 workshop elves take 5 minutes total to wrap 5 identical gifts (1 elf per gift in parallel), how many minutes will it take 100 elves to wrap 100 gifts?",
        "payload": {
            "time_limit": 12,
            "options": {"A": "100 minutes", "B": "20 minutes", "C": "5 minutes", "D": "500 minutes"},
            "wrong_roasts": {
                "A": "Your brain fell for '5-5-5 -> 100-100-100'! Each elf only wraps 1 gift!",
                "B": "Why are 80 elves standing around drinking cocoa?! All 100 work simultaneously!",
                "D": "500 minutes?! That's how you miss Christmas Eve completely!"
            }
        },
        "solution": {"answer": "C"},
        "explanation": "Each elf wraps 1 gift in 5 minutes, so 100 elves working side-by-side finish 100 gifts in 5 minutes."
    },
    {
        "game_slug": "dont-trust-your-brain",
        "sort_order": 7,
        "title": "Trick #7: Reindeer Marathon",
        "difficulty": "Very Hard",
        "prompt": "You are sprinting in the Snowball Marathon and you brilliantly overtake the runner currently in 2nd place. What position are YOU in right now?",
        "payload": {
            "time_limit": 11,
            "options": {"A": "1st place", "B": "2nd place", "C": "3rd place", "D": "Disqualified"},
            "wrong_roasts": {
                "A": "If you pass 2nd place, you only took THEIR spot — 1st place is still ahead of you!",
                "C": "Passing someone doesn't move you BACKWARDS! You stepped into 2nd place!",
                "D": "Tough referee, still wrong! Taking 2nd place's spot puts you in 2nd!"
            }
        },
        "solution": {"answer": "B"},
        "explanation": "Passing the person in 2nd place puts you in 2nd place; 1st place is still ahead of you."
    },
    {
        "game_slug": "dont-trust-your-brain",
        "sort_order": 8,
        "title": "Trick #8: Gold vs Snowflakes",
        "difficulty": "Very Hard",
        "prompt": "On the exact same calibrated workshop scale, which weighs MORE: 1 kilogram of heavy golden bells or 1 kilogram of fluffy snowflakes?",
        "payload": {
            "time_limit": 11,
            "options": {"A": "1 kg of golden bells", "B": "1 kg of snowflakes", "C": "Neither — both weigh 1 kg", "D": "Golden bells when cold"},
            "wrong_roasts": {
                "A": "Classic density trap! Gold is DENSER, but 1 kilogram equals 1 kilogram!",
                "B": "Wait — fluffy doesn't magically gain grams! 1 kg = 1 kg!",
                "D": "Nice science bluff! Both are still literally 1 kilogram!"
            }
        },
        "solution": {"answer": "C"},
        "explanation": "Gold is much denser, so the snowflakes take up more volume, but 1 kg equals 1 kg."
    },
    {
        "game_slug": "dont-trust-your-brain",
        "sort_order": 9,
        "title": "Trick #9: Pre-Discovery Geography",
        "difficulty": "Very Hard",
        "prompt": "Wait carefully before tapping: BEFORE Mount Everest was discovered by surveyors in the 19th century, what was the tallest mountain on Earth?",
        "payload": {
            "time_limit": 10,
            "options": {"A": "K2", "B": "Mount Kilimanjaro", "C": "Mount Everest", "D": "North Pole Iceberg"},
            "wrong_roasts": {
                "A": "Aha!! Just because humans hadn't measured Everest yet doesn't mean K2 got taller!",
                "B": "Even before discovery, Mount Everest was still sitting there being the tallest!",
                "D": "Icebergs melt, instincts crack! Everest was ALWAYS the tallest before discovery!"
            }
        },
        "solution": {"answer": "C"},
        "explanation": "Mount Everest was still the tallest mountain on Earth — it just hadn't been surveyed yet!"
    },
    {
        "game_slug": "dont-trust-your-brain",
        "sort_order": 10,
        "title": "Trick #10: Ice-Fishing Paradox",
        "difficulty": "Very Hard",
        "prompt": "Two fathers and two sons go Christmas ice-fishing together. Each person catches exactly 1 fish, yet only 3 fish are caught in total. Why?",
        "payload": {
            "time_limit": 11,
            "options": {"A": "One dropped his fish", "B": "There were only 3 people (Grandfather, Father, Son)", "C": "Two were twins sharing 1 rod", "D": "A reindeer ate one"},
            "wrong_roasts": {
                "A": "Read closely — EACH caught 1 fish! Zero fish dropped!",
                "C": "Twins still count as two people! Try thinking across 3 generations!",
                "D": "Poor reindeer gets blamed for everything! Grandfather + Father + Son = 3 people!"
            }
        },
        "solution": {"answer": "B"},
        "explanation": "Grandfather, Father, and Son = 3 people total, who form 'two fathers' and 'two sons'."
    },

    # =======================================================================
    # GAME 13: CRACK SANTA'S SECRET CODE (4 Progressive Stages, 6-puzzle pool)
    # =======================================================================
    {
        "game_slug": "crack-santas-secret-code",
        "sort_order": 1,
        "title": "Stage 1A: Symbol Equation Vault",
        "difficulty": "Hard",
        "prompt": "Decode the symbol values carefully (remember multiplication happens BEFORE addition!):",
        "payload": {
            "stage": 1,
            "stage_name": "Symbol Arithmetic",
            "puzzle_lines": [
                "🎄 + 🎄 = 10",
                "🎄 + 🎁 = 13",
                "🎁 - 🔔 = 5",
                "SOLVE:  🎄 + 🎁 × 🔔  =  ?"
            ],
            "hint": "Find 🎄 first (10 ÷ 2 = 5), then 🎁 (13 - 5 = 8), then 🔔 (8 - 5 = 3). Multiply 🎁 × 🔔 BEFORE adding 🎄!",
            "input_placeholder": "Enter number (e.g. 29)"
        },
        "solution": {"answer": "29"},
        "explanation": "🎄 = 5, 🎁 = 8, 🔔 = 3 -> 5 + (8 × 3) = 29."
    },
    {
        "game_slug": "crack-santas-secret-code",
        "sort_order": 2,
        "title": "Stage 1B: Frost Formula Lock",
        "difficulty": "Hard",
        "prompt": "Crack the holiday symbol balance equation (watch brackets and signs):",
        "payload": {
            "stage": 1,
            "stage_name": "Symbol Arithmetic",
            "puzzle_lines": [
                "⭐ + ⭐ + ⭐ = 18",
                "⭐ + ❄️ = 10",
                "❄️ + 🕯️ = 13",
                "SOLVE:  (⭐ × ❄️) - 🕯️ + ⭐  =  ?"
            ],
            "hint": "⭐ = 6, ❄️ = 4, and 🕯️ = 9. Plug those numbers cleanly into (6 × 4) - 9 + 6.",
            "input_placeholder": "Enter number"
        },
        "solution": {"answer": "21"},
        "explanation": "(6 × 4) - 9 + 6 = 24 - 9 + 6 = 21."
    },
    {
        "game_slug": "crack-santas-secret-code",
        "sort_order": 3,
        "title": "Stage 2A: Increasing Differences",
        "difficulty": "Hard",
        "prompt": "Spot the hidden growth rule in Santa's Reindeer Flight Telemetry:",
        "payload": {
            "stage": 2,
            "stage_name": "Number Sequence",
            "puzzle_lines": [
                "SEQUENCE:  2,   6,   12,   20,   30,   [ ? ]"
            ],
            "hint": "Look at the differences between consecutive numbers: +4, +6, +8, +10... What comes next?",
            "input_placeholder": "Next number in sequence"
        },
        "solution": {"answer": "42"},
        "explanation": "Differences grow by +2 each step (+4, +6, +8, +10, +12 -> 30 + 12 = 42)."
    },
    {
        "game_slug": "crack-santas-secret-code",
        "sort_order": 4,
        "title": "Stage 2B: Power Cascade Lock",
        "difficulty": "Hard",
        "prompt": "Unlock the Second Vault Tier by predicting the next binary-cascade term:",
        "payload": {
            "stage": 2,
            "stage_name": "Number Sequence",
            "puzzle_lines": [
                "SEQUENCE:  3,   7,   15,   31,   63,   [ ? ]"
            ],
            "hint": "Each term is (previous × 2) + 1 — or look at powers of 2 minus 1!",
            "input_placeholder": "Next number in sequence"
        },
        "solution": {"answer": "127"},
        "explanation": "63 × 2 + 1 = 127 (also 2^7 - 1)."
    },
    {
        "game_slug": "crack-santas-secret-code",
        "sort_order": 5,
        "title": "Stage 3: Caesar Shift Cipher",
        "difficulty": "Hard",
        "prompt": "Santa shifted every letter FORWARD by +3 places in the A–Z alphabet to hide his VIP Password. Reverse the shift (-3) to decode it!",
        "payload": {
            "stage": 3,
            "stage_name": "Alphabet Cipher",
            "puzzle_lines": [
                "ENCRYPTED WORD:   V D Q W D",
                "RULE: Each letter was encrypted with +3 (A→D, B→E ... X→A)"
            ],
            "hint": "Shift each letter backwards by 3: V(-3)=S, D(-3)=A...",
            "input_placeholder": "Type 5-letter decoded word"
        },
        "solution": {"answer": "SANTA"},
        "explanation": "V→S, D→A, Q→N, W→T, D→A reveals SANTA."
    },
    {
        "game_slug": "crack-santas-secret-code",
        "sort_order": 6,
        "title": "Stage 4: Final Numeric Substitution Key",
        "difficulty": "Very Hard",
        "prompt": "FINAL VAULT DOOR! Convert each A=1 .. Z=26 number code into its letter and enter the 4-letter Christmas Vault Passkey:",
        "payload": {
            "stage": 4,
            "stage_name": "Substitution Cipher",
            "puzzle_lines": [
                "KEY RULE:  A=1, B=2, C=3 ... E=5, F=6 ... S=19, T=20 ... Z=26",
                "VAULT CODE:   7  -  9  -  6  -  20"
            ],
            "hint": "Look closely around E=5 and F=6: 7 is G, 20 is T! What 4-letter holiday word matches 7-9-6-20?",
            "input_placeholder": "Type 4-letter word"
        },
        "solution": {"answer": "GIFT"},
        "explanation": "7=G, 9=I, 6=F, 20=T spells GIFT!"
    },

    # =======================================================================
    # GAME 14: ESCAPE THE CHRISTMAS ROOM (3 Sequential Stages)
    # =======================================================================
    {
        "game_slug": "escape-christmas-room",
        "sort_order": 1,
        "title": "Room 1: Santa's Locked Toy Workshop",
        "difficulty": "Very Hard",
        "prompt": "The workshop brass lock snapped shut! Search objects, grab tools for your Inventory, and crack the 3-digit Workshop Chest Code to unlock the Pantry Door.",
        "payload": {
            "stage": 1,
            "room_title": "Workshop Floor — Stage 1 of 3",
            "scene_theme": "workshop",
            "required_item": "brass_key",
            "hint": "1) Check the Hanging Stocking to collect the Brass Key, 2) Select Brass Key from Inventory or unlock the Clock clue, and combine: Reindeer Hooves minus 1 (3), Days in a Week (7), and December 12 minus 3 (9).",
            "hotspots": [
                {
                    "id": "elf_sofa",
                    "label": "😴 Sleeping Elf",
                    "emoji": "🧝",
                    "x": 14,
                    "y": 58,
                    "reaction": "Barnaby snores loudly: 'Do NOT wake me before Dec 25... unless you brought ginger snaps!'"
                },
                {
                    "id": "stocking",
                    "label": "🧦 Velvet Stocking",
                    "emoji": "🧦",
                    "x": 45,
                    "y": 32,
                    "pickup": {"id": "brass_key", "name": "Brass Chest Key", "emoji": "🗝️"},
                    "reaction": "Aha! Hidden deep inside the giant stocking (under one suspiciously stale fruitcake) you grab the Brass Chest Key!"
                },
                {
                    "id": "clock",
                    "label": "🕰️ Frozen Cuckoo Clock",
                    "emoji": "🕰️",
                    "x": 76,
                    "y": 24,
                    "pickup": {"id": "clock_clue", "name": "Frozen Clock Note", "emoji": "📜"},
                    "reaction": "A cuckoo bird pops out yelling 'STOP TOUCHING MY GEARS!' and drops a riddle note: Digit 1 = Reindeer hooves per deer minus 1 | Digit 2 = Days in a week | Digit 3 = December (12) minus 3."
                },
                {
                    "id": "toy_chest",
                    "label": "🧰 Locked Toy Chest",
                    "emoji": "🧰",
                    "x": 66,
                    "y": 66,
                    "requires_item": "brass_key",
                    "locked_msg": "Click! A keyhole needs turning first — look for a Brass Key in the room before cracking its 3-digit dial!",
                    "reaction": "The Brass Key clicks smoothly! Now enter the 3-digit Clock Riddle code below to pop open the Pantry Door."
                }
            ]
        },
        "solution": {"answer": "379"},
        "explanation": "Reindeer hooves (4-1=3), Days in a week (7), Month 12 - 3 (9) gives code 379."
    },
    {
        "game_slug": "escape-christmas-room",
        "sort_order": 2,
        "title": "Room 2: The Gingerbread Control Pantry",
        "difficulty": "Very Hard",
        "prompt": "You slipped into the Gingerbread Control Pantry! The exit vent is sealed behind a UV Sugar Keypad. Grab the UV Candy Torch to reveal the invisible recipe digits!",
        "payload": {
            "stage": 2,
            "room_title": "Gingerbread Pantry — Stage 2 of 3",
            "scene_theme": "pantry",
            "required_item": "uv_torch",
            "hint": "Collect the UV Candy Torch from the Hot Cocoa Shelf, inspect the Frost-Glass Oven with it equipped, and read the 3 recipe counts in order: Gingerbread Men, Gumdrops, Stars!",
            "hotspots": [
                {
                    "id": "cookie_jar",
                    "label": "🍪 Milk & Cookies",
                    "emoji": "🍪",
                    "x": 18,
                    "y": 62,
                    "reaction": "A tiny sign warns: 'TOUCH SANTA'S COOKIES = INSTANT NAUGHTY LIST FOR 10 YEARS.' Better leave those alone!"
                },
                {
                    "id": "cocoa_shelf",
                    "label": "🔦 Hot Cocoa Shelf",
                    "emoji": "☕",
                    "x": 38,
                    "y": 28,
                    "pickup": {"id": "uv_torch", "name": "UV Candy Torch", "emoji": "🔦"},
                    "reaction": "Behind the marshmallow jars you find a battery-powered UV Candy Torch!"
                },
                {
                    "id": "oven",
                    "label": "🧁 Frosted Oven Door",
                    "emoji": "♨️",
                    "x": 74,
                    "y": 54,
                    "requires_item": "uv_torch",
                    "locked_msg": "Just smudged frosting... If only you had a UV Torch to reveal invisible sugar-ink writing!",
                    "pickup": {"id": "recipe_note", "name": "UV Recipe Code", "emoji": "🧾"},
                    "reaction": "The UV Candy Torch lights up glowing neon ink: 'EMERGENCY EXIT: Bake 2 Gingerbread Men, add 5 Gumdrops, top with 8 Stars — in that exact order!'"
                },
                {
                    "id": "gingerbread_guard",
                    "label": "🫚 Grumpy Gingerbread",
                    "emoji": "🥨",
                    "x": 54,
                    "y": 72,
                    "reaction": "Mr. Snap squeaks: 'Do NOT bite my leg! Check the frosted oven once you find a light!'"
                }
            ]
        },
        "solution": {"answer": "258"},
        "explanation": "2 Gingerbread Men, 5 Gumdrops, 8 Stars unlocked the Sugar Keypad (258)."
    },
    {
        "game_slug": "escape-christmas-room",
        "sort_order": 3,
        "title": "Room 3: Chimney Sleigh Launch Pad",
        "difficulty": "Very Hard",
        "prompt": "One final blast-door separates you from Santa's Sleigh Roof! Power up the Chimney Panel and compute the Master Escape Code using digits from your earlier escape.",
        "payload": {
            "stage": 3,
            "room_title": "Roof Launch Pad — Final Stage 3 of 3",
            "scene_theme": "chimney",
            "required_item": "star_fuse",
            "hint": "Grab the Golden Star Fuse from the Gift Chute, inspect the Polar Flight Map for the 3-digit formula: First digit = (3 + 5) = 8, followed by Christmas Day date (25) -> 825!",
            "hotspots": [
                {
                    "id": "gift_chute",
                    "label": "🎁 Gift Conveyor Chute",
                    "emoji": "🎁",
                    "x": 20,
                    "y": 46,
                    "pickup": {"id": "star_fuse", "name": "Golden Star Fuse", "emoji": "⚡"},
                    "reaction": "Wait — between three fruitcakes you rescue the shiny Golden Star Fuse!"
                },
                {
                    "id": "rudolph_portrait",
                    "label": "🦌 Rudolph Hologram",
                    "emoji": "🦌",
                    "x": 48,
                    "y": 24,
                    "reaction": "Rudolph winks his glowing red nose: 'Hurry up hero, parking patrol charges 50 cookies a minute up here!'"
                },
                {
                    "id": "flight_panel",
                    "label": "🎛️ Sleigh Roof Console",
                    "emoji": "🛰️",
                    "x": 76,
                    "y": 54,
                    "requires_item": "star_fuse",
                    "locked_msg": "Power offline! Slot a Golden Star Fuse into this console first to reveal the Launch Riddle.",
                    "reaction": "ZAP! Systems online! Screen flashes: 'FINAL ESCAPE CODE = [Stage-1 First Digit (3) + Stage-2 Middle Digit (5)] followed by [Christmas Day Day-Number (25)]!'"
                }
            ]
        },
        "solution": {"answer": "825"},
        "explanation": "3 + 5 = 8 combined with Dec 25 ('25') unlocks the chimney roof hatch (825)!"
    },
]

