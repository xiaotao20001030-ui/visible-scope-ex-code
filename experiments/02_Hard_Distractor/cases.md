## qwen3_0_6b q64 california_schools [no_alt] removed=schools.MailCity (TEXT)
- rows=17686 pk=False cross=[] fk=[]
- Q: What is the total number of schools with a mailing city in Hickman belonging to the charter number 00D4?
- SQL: SELECT COUNT(*) FROM schools WHERE CharterNum = '00D4' AND MailCity = 'Hickman'

## qwen3_0_6b q214 toxicology [alt_cross_table] removed=molecule.molecule_id (TEXT)
- rows=343 pk=True cross=[{'column': 'atom.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}, {'column': 'bond.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}] fk=['atom.molecule_id->molecule.molecule_id', 'bond.molecule_id->molecule.molecule_id']
- Q: What type of label is not on molecules with atoms with tin?
- SQL: SELECT DISTINCT T2.label FROM atom AS T1 INNER JOIN molecule AS T2 ON T1.molecule_id = T2.molecule_id WHERE T1.element != 'sn'

## qwen3_0_6b q240 toxicology [alt_cross_table] removed=atom.molecule_id (TEXT)
- rows=9111 pk=False cross=[{'column': 'bond.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}, {'column': 'molecule.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}] fk=['atom.molecule_id->molecule.molecule_id']
- Q: List all the elements of the toxicology of the molecule "TR004".
- SQL: SELECT DISTINCT T.element FROM atom AS T WHERE T.molecule_id = 'TR004'

## qwen3_0_6b q302 toxicology [alt_cross_table] removed=connected.bond_id (TEXT)
- rows=18312 pk=False cross=[{'column': 'bond.bond_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}] fk=['connected.bond_id->bond.bond_id']
- Q: Name the elements that comprise the atoms of bond TR001_2_4.
- SQL: SELECT DISTINCT T1.element FROM atom AS T1 INNER JOIN connected AS T2 ON T1.atom_id = T2.atom_id WHERE T2.bond_id = 'TR001_2_4'

## qwen3_0_6b q307 toxicology [alt_cross_table] removed=atom.atom_id (TEXT)
- rows=9111 pk=True cross=[{'column': 'connected.atom_id', 'overlap': 0.996, 'types': ['TEXT', 'TEXT']}] fk=['connected.atom_id2->atom.atom_id', 'connected.atom_id->atom.atom_id']
- Q: Name the atoms' elements that form bond TR000_2_3.
- SQL: SELECT T2.element FROM connected AS T1 INNER JOIN atom AS T2 ON T1.atom_id = T2.atom_id WHERE T1.bond_id = 'TR000_2_3'

## qwen3_0_6b q316 toxicology [no_alt] removed=molecule.label (TEXT)
- rows=343 pk=False cross=[] fk=[]
- Q: Among the molecules which contain "c" element, which of them are not carcinogenic?
- SQL: SELECT DISTINCT T1.molecule_id FROM atom AS T1 INNER JOIN molecule AS T2 ON T1.molecule_id = T2.molecule_id WHERE T1.element = 'c' AND T2.label = '-'

## qwen3_0_6b q322 toxicology [no_alt] removed=atom.element (TEXT)
- rows=9111 pk=False cross=[] fk=[]
- Q: What is the element of toxicology for the atom with the ID of TR000_1?
- SQL: SELECT T.element FROM atom AS T WHERE T.atom_id = 'TR000_1'

## qwen3_0_6b q362 card_games [no_alt] removed=rulings.text (TEXT)
- rows=87769 pk=False cross=[{'column': 'cards.text', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}, {'column': 'foreign_data.text', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: What is the description about the ruling of card "Condemn"?
- SQL: SELECT T2.text FROM cards AS T1 INNER JOIN rulings AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Condemn'

## qwen3_0_6b q364 card_games [no_alt] removed=cards.name (TEXT)
- rows=56822 pk=False cross=[{'column': 'foreign_data.name', 'overlap': 0.004, 'types': ['TEXT', 'TEXT']}, {'column': 'sets.name', 'overlap': 0.001, 'types': ['TEXT', 'TEXT']}, {'column': 'sqlite_sequence.name', 'overlap': 0.0, 'types': ['TEXT', '']}] fk=[]
- Q: What is the status of card "Cloudchaser Eagle"?
- SQL: SELECT DISTINCT T2.status FROM cards AS T1 INNER JOIN legalities AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Cloudchaser Eagle'

## qwen3_0_6b q366 card_games [no_alt] removed=legalities.format (TEXT)
- rows=427907 pk=False cross=[] fk=[]
- Q: What is the rule of playing card "Benalish Knight"?
- SQL: SELECT T2.format FROM cards AS T1 INNER JOIN legalities AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Benalish Knight'

## qwen3_0_6b q380 card_games [no_alt] removed=cards.frameVersion (TEXT)
- rows=56822 pk=False cross=[] fk=[]
- Q: List the edhrecRank for cards with frame version 2015.
- SQL: SELECT edhrecRank FROM cards WHERE frameVersion = 2015

## qwen3_0_6b q385 card_games [no_alt] removed=rulings.text (TEXT)
- rows=87769 pk=False cross=[{'column': 'cards.text', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}, {'column': 'foreign_data.text', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: Write down the ruling of Beacon of Immortality.
- SQL: SELECT T2.text FROM cards AS T1 INNER JOIN rulings AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Beacon of Immortality'

## qwen3_0_6b q404 card_games [no_alt] removed=set_translations.language (TEXT)
- rows=1210 pk=False cross=[{'column': 'foreign_data.language', 'overlap': 0.625, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: Indicates the name of all the languages into which the set whose number of cards is 309 is translated.
- SQL: SELECT T2.language FROM sets AS T1 INNER JOIN set_translations AS T2 ON T1.code = T2.setCode WHERE T1.baseSetSize = 309

## qwen3_0_6b q438 card_games [no_alt] removed=set_translations.id (INTEGER)
- rows=1210 pk=True cross=[{'column': 'sets.id', 'overlap': 0.455, 'types': ['INTEGER', 'INTEGER']}, {'column': 'cards.id', 'overlap': 0.021, 'types': ['INTEGER', 'INTEGER']}, {'column': 'rulings.id', 'overlap': 0.014, 'types': ['INTEGER', 'INTEGER']}] fk=[]
- Q: Point out the language of set id "174"?
- SQL: SELECT language FROM set_translations WHERE id = 174

## qwen3_0_6b q439 card_games [no_alt] removed=sets.name (TEXT)
- rows=551 pk=False cross=[{'column': 'cards.name', 'overlap': 0.001, 'types': ['TEXT', 'TEXT']}, {'column': 'sqlite_sequence.name', 'overlap': 0.0, 'types': ['TEXT', '']}, {'column': 'foreign_data.name', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: List out the set name of the set code "ALL".
- SQL: SELECT name FROM sets WHERE code = 'ALL'

## qwen3_0_6b q442 card_games [no_alt] removed=sets.baseSetSize (INTEGER)
- rows=551 pk=False cross=[] fk=[]
- Q: Mention the base set size and set code of the set that was in block named "Masques" and "Mirage".
- SQL: SELECT baseSetSize, code FROM sets WHERE block IN ('Masques', 'Mirage')

## qwen3_0_6b q452 card_games [no_alt] removed=cards.name (TEXT)
- rows=56822 pk=False cross=[{'column': 'foreign_data.name', 'overlap': 0.004, 'types': ['TEXT', 'TEXT']}, {'column': 'sets.name', 'overlap': 0.001, 'types': ['TEXT', 'TEXT']}, {'column': 'sqlite_sequence.name', 'overlap': 0.0, 'types': ['TEXT', '']}] fk=[]
- Q: Please list the names of the cards that have a text box.
- SQL: SELECT DISTINCT name FROM cards WHERE isTextless = 0

## qwen3_0_6b q458 card_games [no_alt] removed=cards.availability (TEXT)
- rows=56822 pk=False cross=[] fk=[]
- Q: How many artists have designed a card with a black border color and is available in both "arena" and "mtgo" printing type?
- SQL: SELECT COUNT(CASE WHEN availability LIKE '%arena,mtgo%' AND borderColor = 'black' THEN 1 ELSE NULL END) FROM cards

## qwen3_0_6b q524 card_games [no_alt] removed=cards.artist (TEXT)
- rows=56822 pk=False cross=[] fk=[]
- Q: List the artists who illustrated cards with black borders which are available only in arena.
- SQL: SELECT DISTINCT artist FROM cards WHERE availability = 'arena' AND BorderColor = 'black'

## qwen3_0_6b q537 codebase_community [alt_cross_table] removed=posts.OwnerUserId (INTEGER)
- rows=91966 pk=False cross=[] fk=['posts.OwnerUserId->users.Id']
- Q: How many posts does the user csgillespie own?
- SQL: SELECT COUNT(T1.id) FROM posts AS T1 INNER JOIN users AS T2 ON T1.OwnerUserId = T2.Id WHERE T2.DisplayName = 'csgillespie'

## qwen3_0_6b q541 codebase_community [no_alt] removed=users.DisplayName (TEXT)
- rows=40325 pk=False cross=[] fk=[]
- Q: What is the display name of the user who is the owner of the most valuable post?
- SQL: SELECT T2.DisplayName FROM posts AS T1 INNER JOIN users AS T2 ON T1.OwnerUserId = T2.Id ORDER BY T1.FavoriteCount DESC LIMIT 1

## qwen3_0_6b q542 codebase_community [no_alt] removed=users.DisplayName (TEXT)
- rows=40325 pk=False cross=[] fk=[]
- Q: What is the total number of comments of all the posts owned by csgillespie?
- SQL: SELECT SUM(T1.CommentCount) FROM posts AS T1 INNER JOIN users AS T2 ON T1.OwnerUserId = T2.Id WHERE T2.DisplayName = 'csgillespie'

## qwen3_0_6b q544 codebase_community [no_alt] removed=users.DisplayName (TEXT)
- rows=40325 pk=False cross=[] fk=[]
- Q: What is the display name of the user who last edited the post "Examples for teaching: Correlation does not mean causation"?
- SQL: SELECT T2.DisplayName FROM posts AS T1 INNER JOIN users AS T2 ON T1.LastEditorUserId = T2.Id WHERE T1.Title = 'Examples for teaching: Correlation does not mean causation'

## qwen3_0_6b q549 codebase_community [no_alt] removed=posts.Body (TEXT)
- rows=91966 pk=False cross=[] fk=[]
- Q: From which post is the tag "bayesian" excerpted from? Please give the body of the post.
- SQL: SELECT T2.Body FROM tags AS T1 INNER JOIN posts AS T2 ON T2.Id = T1.ExcerptPostId WHERE T1.TagName = 'bayesian'

## qwen3_0_6b q553 codebase_community [no_alt] removed=badges.Date (DATETIME)
- rows=79851 pk=False cross=[] fk=[]
- Q: Among the badges obtained by csgillespie, how many of them were obtained in the year 2011?
- SQL: SELECT COUNT(T1.Id) FROM badges AS T1 INNER JOIN users AS T2 ON T1.UserId = T2.Id WHERE STRFTIME('%Y', T1.Date) = '2011' AND T2.DisplayName = 'csgillespie'

## qwen3_0_6b q574 codebase_community [no_alt] removed=users.WebsiteUrl (TEXT)
- rows=40325 pk=False cross=[] fk=[]
- Q: Which user has the website URL listed at 'http://stackoverflow.com'
- SQL: SELECT DisplayName FROM users WHERE WebsiteUrl = 'http://stackoverflow.com'

## qwen3_0_6b q579 codebase_community [alt_cross_table] removed=comments.PostId (INTEGER)
- rows=174285 pk=False cross=[{'column': 'postHistory.PostId', 'overlap': 0.581, 'types': ['INTEGER', 'INTEGER']}, {'column': 'postLinks.PostId', 'overlap': 0.108, 'types': ['INTEGER', 'INTEGER']}, {'column': 'votes.PostId', 'overlap': 0.096, 'types': ['INTEGER', 'INTEGER']}] fk=['comments.PostId->posts.Id']
- Q: Write all comments made on the post titled 'How does gentle boosting differ from AdaBoost?'
- SQL: SELECT T1.Text FROM comments AS T1 INNER JOIN posts AS T2 ON T1.PostId = T2.Id WHERE T2.Title = 'How does gentle boosting differ from AdaBoost?'

## qwen3_0_6b q616 codebase_community [no_alt] removed=comments.Score (INTEGER)
- rows=174285 pk=False cross=[{'column': 'posts.Score', 'overlap': 0.277, 'types': ['INTEGER', 'INTEGER']}] fk=[]
- Q: What is the comment's rating score of the post which was created on 7/19/2010 7:19:56 PM
- SQL: SELECT T1.Score FROM comments AS T1 INNER JOIN posts AS T2 ON T1.PostId = T2.Id WHERE T1.CreationDate = '2010-07-19 19:19:56.0'

## qwen3_0_6b q622 codebase_community [no_alt] removed=users.DisplayName (TEXT)
- rows=40325 pk=False cross=[] fk=[]
- Q: State the name of badge that the user whose display name is "Sharpie" obtained.
- SQL: SELECT DISTINCT T2.Name FROM users AS T1 INNER JOIN badges AS T2 ON T1.Id = T2.UserId WHERE T1.DisplayName = 'Sharpie'

## qwen3_0_6b q645 codebase_community [alt_cross_table] removed=comments.UserId (INTEGER)
- rows=174285 pk=False cross=[{'column': 'postHistory.UserId', 'overlap': 0.575, 'types': ['INTEGER', 'INTEGER']}, {'column': 'badges.UserId', 'overlap': 0.475, 'types': ['INTEGER', 'INTEGER']}, {'column': 'votes.UserId', 'overlap': 0.026, 'types': ['INTEGER', 'INTEGER']}] fk=['comments.UserId->users.Id']
- Q: How many negative comments were given by user ID 13?
- SQL: SELECT COUNT(Id) FROM comments WHERE UserId = 13 AND Score < 60

## qwen3_0_6b q661 codebase_community [no_alt] removed=users.Age (INTEGER)
- rows=40325 pk=False cross=[] fk=[]
- Q: How old is the most influential user?
- SQL: SELECT Age FROM users WHERE Reputation = ( SELECT MAX(Reputation) FROM users )

## qwen3_0_6b q674 codebase_community [no_alt] removed=users.DisplayName (TEXT)
- rows=40325 pk=False cross=[] fk=[]
- Q: Who has the highest reputation? Please give the display name.
- SQL: SELECT DisplayName FROM users WHERE Reputation = ( SELECT MAX(Reputation) FROM users )

## qwen3_0_6b q695 codebase_community [no_alt] removed=badges.Name (TEXT)
- rows=79851 pk=False cross=[] fk=[]
- Q: How many users were awarded with 'Citizen Patrol' badge?
- SQL: SELECT COUNT(DISTINCT UserId) FROM badges WHERE Name = 'Citizen Patrol'

## qwen3_0_6b q700 codebase_community [no_alt] removed=votes.BountyAmount (INTEGER)
- rows=38930 pk=False cross=[] fk=[]
- Q: Identify the number of posts that offer a bounty amount over 30.
- SQL: SELECT COUNT(id) FROM votes WHERE BountyAmount >= 30;

## qwen3_0_6b q714 codebase_community [alt_cross_table] removed=comments.UserId (INTEGER)
- rows=174285 pk=False cross=[{'column': 'postHistory.UserId', 'overlap': 0.575, 'types': ['INTEGER', 'INTEGER']}, {'column': 'badges.UserId', 'overlap': 0.475, 'types': ['INTEGER', 'INTEGER']}, {'column': 'votes.UserId', 'overlap': 0.026, 'types': ['INTEGER', 'INTEGER']}] fk=['comments.UserId->users.Id']
- Q: List the comments commented by the user with a username of Harvey Motulsky.
- SQL: SELECT T1.Text FROM comments AS T1 INNER JOIN users AS T2 ON T1.UserId = T2.Id WHERE T2.DisplayName = 'Harvey Motulsky'

## qwen3_0_6b q724 superhero [no_alt] removed=superhero.superhero_name (TEXT)
- rows=750 pk=False cross=[] fk=[]
- Q: Please list the superhero names of all the superheroes that have blue eyes and blond hair.
- SQL: SELECT T1.superhero_name FROM superhero AS T1 INNER JOIN colour AS T2 ON T1.eye_colour_id = T2.id INNER JOIN colour AS T3 ON T1.hair_colour_id = T3.id WHERE T2.colour = 'Blue' AND T3.colour = 'Blond'

## qwen3_0_6b q733 superhero [alt_cross_table] removed=colour.id (INTEGER)
- rows=35 pk=True cross=[{'column': 'publisher.id', 'overlap': 0.714, 'types': ['INTEGER', 'INTEGER']}, {'column': 'race.id', 'overlap': 0.574, 'types': ['INTEGER', 'INTEGER']}, {'column': 'superpower.id', 'overlap': 0.21, 'types': ['INTEGER', 'INTEGER']}] fk=['superhero.skin_colour_id->colour.id', 'superhero.hair_colour_id->colour.id', 'superhero.eye_colour_id->colour.id']
- Q: How many gold-eyed superheroes did Marvel Comics publish?
- SQL: SELECT COUNT(T1.id) FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id INNER JOIN colour AS T3 ON T1.eye_colour_id = T3.id WHERE T2.publisher_name = 'Marvel Comics' AND T3.colour = 'Gold'

## qwen3_0_6b q745 superhero [alt_cross_table] removed=publisher.id (INTEGER)
- rows=25 pk=True cross=[{'column': 'colour.id', 'overlap': 0.714, 'types': ['INTEGER', 'INTEGER']}, {'column': 'race.id', 'overlap': 0.41, 'types': ['INTEGER', 'INTEGER']}, {'column': 'attribute.id', 'overlap': 0.24, 'types': ['INTEGER', 'INTEGER']}] fk=['superhero.publisher_id->publisher.id']
- Q: Give the publisher ID of Star Trek.
- SQL: SELECT id FROM publisher WHERE publisher_name = 'Star Trek'

## qwen3_0_6b q755 superhero [alt_cross_table] removed=race.id (INTEGER)
- rows=61 pk=True cross=[{'column': 'colour.id', 'overlap': 0.574, 'types': ['INTEGER', 'INTEGER']}, {'column': 'publisher.id', 'overlap': 0.41, 'types': ['INTEGER', 'INTEGER']}, {'column': 'superpower.id', 'overlap': 0.365, 'types': ['INTEGER', 'INTEGER']}] fk=['superhero.race_id->race.id']
- Q: List down at least five full name of Demi-God superheroes.
- SQL: SELECT T1.full_name FROM superhero AS T1 INNER JOIN race AS T2 ON T1.race_id = T2.id WHERE T2.race = 'Demi-God'

## qwen3_0_6b q784 superhero [alt_cross_table] removed=race.id (INTEGER)
- rows=61 pk=True cross=[{'column': 'colour.id', 'overlap': 0.574, 'types': ['INTEGER', 'INTEGER']}, {'column': 'publisher.id', 'overlap': 0.41, 'types': ['INTEGER', 'INTEGER']}, {'column': 'superpower.id', 'overlap': 0.365, 'types': ['INTEGER', 'INTEGER']}] fk=['superhero.race_id->race.id']
- Q: Provide the full names of vampire heroes.
- SQL: SELECT T1.full_name FROM superhero AS T1 INNER JOIN race AS T2 ON T1.race_id = T2.id WHERE T2.race = 'Vampire'

## qwen3_0_6b q793 superhero [alt_cross_table] removed=superhero.gender_id (INTEGER)
- rows=750 pk=False cross=[] fk=['superhero.gender_id->gender.id']
- Q: Among the superheroes with the race of god/eternal, how many of them are male
- SQL: SELECT COUNT(*) FROM superhero AS T1 INNER JOIN race AS T2 ON T1.race_id = T2.id INNER JOIN gender AS T3 ON T3.id = T1.gender_id WHERE T1.race_id = 21 AND T1.gender_id = 1

## qwen3_0_6b q832 superhero [no_alt] removed=superhero.superhero_name (TEXT)
- rows=750 pk=False cross=[] fk=[]
- Q: Name the tallest superhero.
- SQL: SELECT superhero_name FROM superhero ORDER BY height_cm DESC, superhero_name ASC LIMIT 1

## qwen3_0_6b q833 superhero [no_alt] removed=superhero.superhero_name (TEXT)
- rows=750 pk=False cross=[] fk=[]
- Q: Name the superhero, otherwise known as Charles Chandler.
- SQL: SELECT superhero_name FROM superhero WHERE full_name = 'Charles Chandler'

## qwen3_0_6b q859 formula_1 [alt_cross_table] removed=qualifying.driverId (INTEGER)
- rows=6967 pk=False cross=[{'column': 'lapTimes.driverId', 'overlap': 0.789, 'types': ['INTEGER', 'INTEGER']}, {'column': 'pitStops.driverId', 'overlap': 0.358, 'types': ['INTEGER', 'INTEGER']}, {'column': 'drivers.driverId', 'overlap': 0.18, 'types': ['INTEGER', 'INTEGER']}] fk=['qualifying.driverId->drivers.driverId']
- Q: What's Bruno Senna's Q1 result in the qualifying race No. 354?
- SQL: SELECT T1.q1 FROM qualifying AS T1 INNER JOIN drivers AS T2 ON T2.driverId = T1.driverId WHERE T1.raceId = 354 AND T2.forename = 'Bruno' AND T2.surname = 'Senna'

## qwen3_0_6b q863 formula_1 [alt_cross_table] removed=seasons.year (INTEGER)
- rows=68 pk=True cross=[{'column': 'races.year', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=['races.year->seasons.year']
- Q: Show me the season page of year when the race No. 901 took place.
- SQL: SELECT T2.url FROM races AS T1 INNER JOIN seasons AS T2 ON T2.year = T1.year WHERE T1.raceId = 901

## qwen3_0_6b q870 formula_1 [no_alt] removed=drivers.forename (TEXT)
- rows=840 pk=False cross=[] fk=[]
- Q: What's Lucas di Grassi's Q1 result in the race No. 345?
- SQL: SELECT T1.q1 FROM qualifying AS T1 INNER JOIN drivers AS T2 ON T2.driverId = T1.driverId WHERE T1.raceId = 345 AND T2.forename = 'Lucas' AND T2.surname = 'di Grassi'

## qwen3_0_6b q876 formula_1 [no_alt] removed=races.date (DATE)
- rows=954 pk=False cross=[] fk=[]
- Q: For the race happened in 2015/11/29, how many drivers did not finish the race?
- SQL: SELECT COUNT(T2.driverId) FROM races AS T1 INNER JOIN results AS T2 ON T2.raceId = T1.raceId WHERE T1.date = '2015-11-29' AND T2.time IS NULL

## qwen3_0_6b q878 formula_1 [alt_cross_table] removed=lapTimes.driverId (INTEGER)
- rows=400524 pk=True cross=[{'column': 'qualifying.driverId', 'overlap': 0.789, 'types': ['INTEGER', 'INTEGER']}, {'column': 'pitStops.driverId', 'overlap': 0.446, 'types': ['INTEGER', 'INTEGER']}, {'column': 'drivers.driverId', 'overlap': 0.144, 'types': ['INTEGER', 'INTEGER']}] fk=['lapTimes.driverId->drivers.driverId']
- Q: Who was the driver that got the best lap time in the race No. 348? Give his full name.
- SQL: SELECT T2.forename, T2.surname FROM lapTimes AS T1 INNER JOIN drivers AS T2 ON T2.driverId = T1.driverId WHERE T1.raceId = 348 ORDER BY T1.time ASC LIMIT 1

## qwen3_0_6b q941 formula_1 [no_alt] removed=drivers.forename (TEXT)
- rows=840 pk=False cross=[] fk=[]
- Q: How many points did Lewis Hamilton get in total in all the Formula_1 races he participated?
- SQL: SELECT SUM(T2.points) FROM drivers AS T1 INNER JOIN results AS T2 ON T1.driverId = T2.driverId WHERE T1.forename = 'Lewis' AND T1.surname = 'Hamilton'

## qwen3_0_6b q945 formula_1 [alt_cross_table] removed=circuits.circuitId (INTEGER)
- rows=72 pk=True cross=[{'column': 'races.circuitId', 'overlap': 0.986, 'types': ['INTEGER', 'INTEGER']}] fk=['races.circuitId->circuits.circuitId']
- Q: How many circuits are there in Adelaide, Australia?
- SQL: SELECT COUNT(circuitId) FROM circuits WHERE location = 'Adelaide' AND country = 'Australia'

## qwen3_0_6b q960 formula_1 [no_alt] removed=results.fastestLapSpeed (TEXT)
- rows=23179 pk=False cross=[] fk=[]
- Q: What is the average of fastest lap speed in the 2009 Spanish Grand Prix race?
- SQL: SELECT AVG(T1.fastestLapSpeed) FROM results AS T1 INNER JOIN races AS T2 on T1.raceId = T2.raceId WHERE T2.year = 2009 AND T2.name = 'Spanish Grand Prix'

## qwen3_0_6b q995 formula_1 [alt_cross_table] removed=drivers.driverId (INTEGER)
- rows=840 pk=True cross=[{'column': 'results.driverId', 'overlap': 0.999, 'types': ['INTEGER', 'INTEGER']}, {'column': 'driverStandings.driverId', 'overlap': 0.992, 'types': ['INTEGER', 'INTEGER']}, {'column': 'qualifying.driverId', 'overlap': 0.18, 'types': ['INTEGER', 'INTEGER']}] fk=['driverStandings.driverId->drivers.driverId', 'lapTimes.driverId->drivers.driverId', 'pitStops.driverId->drivers.driverId', 'qualifying.driverId->drivers.driverId', 'results.driverId->drivers.driverId']
- Q: What is the average score of Lewis Hamilton among all the Turkish Grand Prix?
- SQL: SELECT AVG(T2.points) FROM drivers AS T1 INNER JOIN driverStandings AS T2 ON T1.driverId = T2.driverId INNER JOIN races AS T3 ON T3.raceId = T2.raceId WHERE T1.forename = 'Lewis' AND T1.surname = 'Hamilton' AND T3.name = 'Turkish Grand Prix'

## qwen3_0_6b q1020 european_football_2 [alt_cross_table] removed=Player_Attributes.player_api_id (INTEGER)
- rows=183978 pk=False cross=[{'column': 'Player.player_api_id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=['Player_Attributes.player_api_id->Player.player_api_id']
- Q: Which player has the highest overall rating? Indicate the player's api id.
- SQL: SELECT player_api_id FROM Player_Attributes ORDER BY overall_rating DESC LIMIT 1

## qwen3_0_6b q1021 european_football_2 [no_alt] removed=Player.height (INTEGER)
- rows=11060 pk=False cross=[] fk=[]
- Q: What is the height of the tallest player? Indicate his name.
- SQL: SELECT player_name, height FROM Player ORDER BY height DESC LIMIT 1

## qwen3_0_6b q1047 european_football_2 [alt_cross_table] removed=Player_Attributes.player_api_id (INTEGER)
- rows=183978 pk=False cross=[{'column': 'Player.player_api_id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=['Player_Attributes.player_api_id->Player.player_api_id']
- Q: What is the football player Francois Affolter header's finishing rate on 18/09/2014?
- SQL: SELECT t2.heading_accuracy 
FROM Player AS t1 
INNER JOIN Player_Attributes AS t2 ON t1.player_api_id = t2.player_api_id 
WHERE t1.player_name = 'Francois Affolter' 
AND t2.`date` >= '2014-09-18 00:00:00' 
AND t2.`date` < '2014-09-19 00:00:00'

## qwen3_0_6b q1049 european_football_2 [alt_cross_table] removed=League.id (INTEGER)
- rows=11 pk=True cross=[{'column': 'Country.id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}, {'column': 'Team.id', 'overlap': 0.003, 'types': ['INTEGER', 'INTEGER']}, {'column': 'Team_Attributes.id', 'overlap': 0.001, 'types': ['INTEGER', 'INTEGER']}] fk=[]
- Q: How many matches in the 2015/2016 season were held in Scotland Premier League?
- SQL: SELECT COUNT(t2.id) FROM League AS t1 INNER JOIN Match AS t2 ON t1.id = t2.league_id WHERE t2.season = '2015/2016' AND t1.name = 'Scotland Premier League'

## qwen3_0_6b q1059 european_football_2 [no_alt] removed=Player.height (INTEGER)
- rows=11060 pk=False cross=[] fk=[]
- Q: Please list player names which are higher than 180.
- SQL: SELECT player_name FROM Player WHERE height > 180

## qwen3_0_6b q1066 european_football_2 [alt_cross_table] removed=Team.team_api_id (INTEGER)
- rows=299 pk=False cross=[{'column': 'Team_Attributes.team_api_id', 'overlap': 0.963, 'types': ['INTEGER', 'INTEGER']}] fk=['Team_Attributes.team_api_id->Team.team_api_id', 'Match.away_team_api_id->Team.team_api_id', 'Match.home_team_api_id->Team.team_api_id']
- Q: What is the passing class of CLB team?
- SQL: SELECT t2.buildUpPlayPassingClass 
FROM Team AS t1 
INNER JOIN Team_Attributes AS t2 ON t1.team_api_id = t2.team_api_id 
WHERE t1.team_short_name = 'CLB'
ORDER BY t2.id DESC 
LIMIT 1;

## qwen3_0_6b q1089 european_football_2 [alt_cross_table] removed=Country.id (INTEGER)
- rows=11 pk=True cross=[{'column': 'League.id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}, {'column': 'Team.id', 'overlap': 0.003, 'types': ['INTEGER', 'INTEGER']}, {'column': 'Team_Attributes.id', 'overlap': 0.001, 'types': ['INTEGER', 'INTEGER']}] fk=['League.country_id->Country.id']
- Q: How many matches in the 2008/2009 season were held in Belgium?
- SQL: SELECT COUNT(t2.id) FROM Country AS t1 INNER JOIN Match AS t2 ON t1.id = t2.country_id WHERE t1.name = 'Belgium' AND t2.season = '2008/2009'

## qwen3_0_6b q1097 european_football_2 [alt_cross_table] removed=Player_Attributes.player_api_id (INTEGER)
- rows=183978 pk=False cross=[{'column': 'Player.player_api_id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=['Player_Attributes.player_api_id->Player.player_api_id']
- Q: What is Aaron Lennox's total crossing score?
- SQL: SELECT SUM(t2.crossing) FROM Player AS t1 INNER JOIN Player_Attributes AS t2 ON t1.player_api_id = t2.player_api_id WHERE t1.player_name = 'Aaron Lennox'

## qwen3_0_6b q1098 european_football_2 [alt_cross_table] removed=Team_Attributes.team_api_id (INTEGER)
- rows=1458 pk=False cross=[{'column': 'Team.team_api_id', 'overlap': 0.963, 'types': ['INTEGER', 'INTEGER']}] fk=['Team_Attributes.team_api_id->Team.team_api_id']
- Q: What is Ajax's highest chance creation passing score and what is it classified as?
- SQL: SELECT t2.chanceCreationPassing, t2.chanceCreationPassingClass FROM Team AS t1 INNER JOIN Team_Attributes AS t2 ON t1.team_api_id = t2.team_api_id WHERE t1.team_long_name = 'Ajax' ORDER BY t2.chanceCreationPassing DESC LIMIT 1

## qwen3_0_6b q1104 european_football_2 [no_alt] removed=Player.player_name (TEXT)
- rows=11060 pk=False cross=[] fk=[]
- Q: What was the potiential for Francesco Parravicini on 2010/8/30?
- SQL: SELECT t2.potential FROM Player AS t1 INNER JOIN Player_Attributes AS t2 ON t1.player_api_id = t2.player_api_id WHERE SUBSTR(t2.`date`, 1, 10) = '2010-08-30' AND t1.player_name = 'Francesco Parravicini'

## qwen3_0_6b q1109 european_football_2 [no_alt] removed=Team_Attributes.date (TEXT)
- rows=1458 pk=False cross=[{'column': 'Player_Attributes.date', 'overlap': 0.03, 'types': ['TEXT', 'TEXT']}, {'column': 'Match.date', 'overlap': 0.003, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: How was the build up play dribbling class for "LEI" on 2015/9/10?
- SQL: SELECT t2.buildUpPlayDribblingClass 
FROM Team AS t1 
INNER JOIN Team_Attributes AS t2 ON t1.team_api_id = t2.team_api_id 
WHERE t1.team_short_name = 'LEI' 
  AND t2.`date` >= '2015-09-10 00:00:00' 
  AND t2.`date` < '2015-09-11 00:00:00'

## qwen3_0_6b q1116 european_football_2 [no_alt] removed=Player.player_name (TEXT)
- rows=11060 pk=False cross=[] fk=[]
- Q: List down the tallest players' name.
- SQL: SELECT player_name FROM (SELECT player_name, height, DENSE_RANK() OVER (ORDER BY height DESC) as rank FROM Player) WHERE rank = 1

## qwen3_0_6b q1141 european_football_2 [no_alt] removed=Team_Attributes.buildUpPlaySpeedClass (TEXT)
- rows=1458 pk=False cross=[] fk=[]
- Q: Does the KSV Cercle Brugge team have a slow, balanced or fast speed class?
- SQL: SELECT DISTINCT t1.buildUpPlaySpeedClass FROM Team_Attributes AS t1 INNER JOIN Team AS t2 ON t1.team_api_id = t2.team_api_id WHERE t2.team_long_name = 'KSV Cercle Brugge'

## qwen3_0_6b q1178 thrombosis_prediction [alt_cross_table] removed=Patient.ID (INTEGER)
- rows=1238 pk=True cross=[{'column': 'Laboratory.ID', 'overlap': 0.244, 'types': ['INTEGER', 'INTEGER']}, {'column': 'Examination.ID', 'overlap': 0.056, 'types': ['INTEGER', 'INTEGER']}] fk=['Examination.ID->Patient.ID', 'Laboratory.ID->Patient.ID']
- Q: What was the gender of the first AORTITIS diagnosed patient?
- SQL: SELECT SEX FROM Patient WHERE Diagnosis = 'AORTITIS' AND `First Date` IS NOT NULL ORDER BY `First Date` ASC, ID DESC LIMIT 1

## qwen3_0_6b q1210 thrombosis_prediction [no_alt] removed=Laboratory.LDH (INTEGER)
- rows=13908 pk=False cross=[] fk=[]
- Q: What is the average index of the lactate dehydrogenase (LDH) for all patients with lactate dehydrogenase (LDH) within the normal range.
- SQL: SELECT AVG(LDH) FROM Laboratory WHERE LDH < 500

## qwen3_0_6b q1253 thrombosis_prediction [no_alt] removed=Laboratory.IGA (INTEGER)
- rows=13908 pk=False cross=[] fk=[]
- Q: For the patient who has the highest Ig A within the normal range, what is his or her diagnosis?
- SQL: SELECT patientData.Diagnosis FROM Patient AS patientData INNER JOIN Laboratory AS labData ON patientData.ID = labData.ID WHERE labData.IGA BETWEEN 80 AND 500 ORDER BY labData.IGA DESC, patientData.ID LIMIT 1

## qwen3_0_6b q1346 student_club [no_alt] removed=member.phone (TEXT)
- rows=33 pk=False cross=[] fk=[]
- Q: Tell the phone number of "Carlo Jacobs".
- SQL: SELECT phone FROM member WHERE first_name = 'Carlo' AND last_name = 'Jacobs'

## qwen3_0_6b q1362 student_club [no_alt] removed=zip_code.county (TEXT)
- rows=41877 pk=False cross=[] fk=[]
- Q: How many cities are there in Orange County, Virginia?
- SQL: SELECT COUNT(city) FROM zip_code WHERE county = 'Orange County' AND state = 'Virginia'

## qwen3_0_6b q1368 student_club [no_alt] removed=major.major_name (TEXT)
- rows=113 pk=False cross=[] fk=[]
- Q: What does the person with the phone number "809-555-3360" major in?
- SQL: SELECT T2.major_name FROM member AS T1 INNER JOIN major AS T2 ON T1.link_to_major = T2.major_id WHERE T1.phone = '809-555-3360'

## qwen3_0_6b q1378 student_club [no_alt] removed=budget.spent (REAL)
- rows=52 pk=False cross=[] fk=[]
- Q: What is the highest amount of budget spend for an event?
- SQL: SELECT MAX(spent) FROM budget

## qwen3_0_6b q1380 student_club [no_alt] removed=budget.spent (REAL)
- rows=52 pk=False cross=[] fk=[]
- Q: What is the total amount of money spent for food?
- SQL: SELECT SUM(spent) FROM budget WHERE category = 'Food'

## qwen3_0_6b q1393 student_club [no_alt] removed=member.email (TEXT)
- rows=33 pk=False cross=[] fk=[]
- Q: Provide the full name and email address of the Student_Club's Secretary.
- SQL: SELECT first_name, last_name, email FROM member WHERE position = 'Secretary'

## qwen3_0_6b q1397 student_club [no_alt] removed=budget.category (TEXT)
- rows=52 pk=False cross=[] fk=[]
- Q: On average, how much did the Student_Club spend on food for the typical event in the past?
- SQL: SELECT SUM(spent) / COUNT(spent) FROM budget WHERE category = 'Food' AND event_status = 'Closed'

## qwen3_0_6b q1424 student_club [no_alt] removed=member.position (TEXT)
- rows=33 pk=False cross=[] fk=[]
- Q: Among the members, how many of them have an extra large t-shirt size?
- SQL: SELECT COUNT(member_id) FROM member WHERE position = 'Member' AND t_shirt_size = 'X-Large'

## qwen3_0_6b q1435 student_club [no_alt] removed=event.event_name (TEXT)
- rows=42 pk=False cross=[] fk=[]
- Q: List the names of closed event as "game" that was closed from 3/15/2019 to 3/20/2020.
- SQL: SELECT DISTINCT event_name FROM event WHERE type = 'Game' AND date(SUBSTR(event_date, 1, 10)) BETWEEN '2019-03-15' AND '2020-03-20' AND status = 'Closed'

## qwen3_0_6b q1515 debit_card_specializing [no_alt] removed=customers.Segment (TEXT)
- rows=32461 pk=False cross=[{'column': 'gasstations.Segment', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: What segment did the customer have at 2012/8/23 21:20:00?
- SQL: SELECT T2.Segment FROM transactions_1k AS T1 INNER JOIN customers AS T2 ON T1.CustomerID = T2.CustomerID WHERE T1.date = '2012-08-23' AND T1.time = '21:20:00'

## qwen3_0_6b q1521 debit_card_specializing [no_alt] removed=transactions_1k.Time (TEXT)
- rows=1000 pk=False cross=[] fk=[]
- Q: For all the transactions happened during 8:00-9:00 in 2012/8/26, how many happened in CZE?
- SQL: SELECT COUNT(T1.TransactionID) FROM transactions_1k AS T1 INNER JOIN gasstations AS T2 ON T1.GasStationID = T2.GasStationID WHERE T1.Date = '2012-08-26' AND T1.Time BETWEEN '08:00:00' AND '09:00:00' AND T2.Country = 'CZE'

## qwen2_5_coder_1_5b q58 california_schools [no_alt] removed=schools.Ext (TEXT)
- rows=17686 pk=False cross=[] fk=[]
- Q: What is the phone number and extension number for the school with the zip code 95203-3704? Indicate the school's name.
- SQL: SELECT Phone, Ext, School FROM schools WHERE Zip = '95203-3704'

## qwen2_5_coder_1_5b q64 california_schools [no_alt] removed=schools.MailCity (TEXT)
- rows=17686 pk=False cross=[] fk=[]
- Q: What is the total number of schools with a mailing city in Hickman belonging to the charter number 00D4?
- SQL: SELECT COUNT(*) FROM schools WHERE CharterNum = '00D4' AND MailCity = 'Hickman'

## qwen2_5_coder_1_5b q90 financial [alt_cross_table] removed=account.district_id (INTEGER)
- rows=4500 pk=False cross=[{'column': 'client.district_id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}, {'column': 'district.district_id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=['account.district_id->district.district_id']
- Q: How many accounts who have region in Prague are eligible for loans?
- SQL: SELECT COUNT(T1.account_id) FROM account AS T1 INNER JOIN loan AS T2 ON T1.account_id = T2.account_id INNER JOIN district AS T3 ON T1.district_id = T3.district_id WHERE T3.A3 = 'Prague'

## qwen2_5_coder_1_5b q107 financial [alt_cross_table] removed=district.district_id (INTEGER)
- rows=77 pk=True cross=[{'column': 'account.district_id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}, {'column': 'client.district_id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=['account.district_id->district.district_id', 'client.district_id->district.district_id']
- Q: What is the gender of the oldest client who opened his/her account in the highest average salary branch?
- SQL: SELECT T2.gender FROM district AS T1 INNER JOIN client AS T2 ON T1.district_id = T2.district_id ORDER BY T1.A11 DESC, T2.birth_date ASC LIMIT 1

## qwen2_5_coder_1_5b q120 financial [no_alt] removed=account.date (DATE)
- rows=4500 pk=False cross=[{'column': 'trans.date', 'overlap': 0.701, 'types': ['DATE', 'DATE']}, {'column': 'loan.date', 'overlap': 0.21, 'types': ['DATE', 'DATE']}] fk=[]
- Q: From Year 1995 to 2000, who are the accounts holders from 'east Bohemia'. State the account ID the frequency of statement issuance.
- SQL: SELECT T1.account_id, T1.frequency FROM account AS T1 INNER JOIN district AS T2 ON T1.district_id = T2.district_id WHERE T2.A3 = 'east Bohemia' AND STRFTIME('%Y', T1.date) BETWEEN '1995' AND '2000'

## qwen2_5_coder_1_5b q165 financial [no_alt] removed=trans.trans_id (INTEGER)
- rows=1056320 pk=True cross=[] fk=[]
- Q: Please list all the transactions made by accounts from district 5.
- SQL: SELECT T3.trans_id FROM district AS T1 INNER JOIN account AS T2 ON T1.district_id = T2.district_id INNER JOIN trans AS T3 ON T2.account_id = T3.account_id WHERE T1.district_id = 5

## qwen2_5_coder_1_5b q167 financial [alt_cross_table] removed=disp.disp_id (INTEGER)
- rows=5369 pk=True cross=[{'column': 'card.disp_id', 'overlap': 0.166, 'types': ['INTEGER', 'INTEGER']}] fk=['card.disp_id->disp.disp_id']
- Q: List all the clients' IDs whose junior credit cards were issued after 1996.
- SQL: SELECT T2.client_id FROM card AS T1 INNER JOIN disp AS T2 ON T1.disp_id = T2.disp_id WHERE T1.type = 'junior' AND T1.issued >= '1997-01-01'

## qwen2_5_coder_1_5b q235 toxicology [alt_cross_table] removed=molecule.molecule_id (TEXT)
- rows=343 pk=True cross=[{'column': 'atom.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}, {'column': 'bond.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}] fk=['atom.molecule_id->molecule.molecule_id', 'bond.molecule_id->molecule.molecule_id']
- Q: How many molecules are carcinogenic and have the bromine element?
- SQL: SELECT COUNT(DISTINCT T2.molecule_id) FROM atom AS T1 INNER JOIN molecule AS T2 ON T1.molecule_id = T2.molecule_id WHERE T2.label = '+' AND T1.element = 'br'

## qwen2_5_coder_1_5b q238 toxicology [alt_cross_table] removed=bond.molecule_id (TEXT)
- rows=9156 pk=False cross=[{'column': 'atom.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}, {'column': 'molecule.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}] fk=['bond.molecule_id->molecule.molecule_id']
- Q: How many molecules have a triple bond type?
- SQL: SELECT COUNT(DISTINCT T.molecule_id) FROM bond AS T WHERE T.bond_type = '#'

## qwen2_5_coder_1_5b q240 toxicology [alt_cross_table] removed=atom.molecule_id (TEXT)
- rows=9111 pk=False cross=[{'column': 'bond.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}, {'column': 'molecule.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}] fk=['atom.molecule_id->molecule.molecule_id']
- Q: List all the elements of the toxicology of the molecule "TR004".
- SQL: SELECT DISTINCT T.element FROM atom AS T WHERE T.molecule_id = 'TR004'

## qwen2_5_coder_1_5b q249 toxicology [alt_cross_table] removed=connected.bond_id (TEXT)
- rows=18312 pk=False cross=[{'column': 'bond.bond_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}] fk=['connected.bond_id->bond.bond_id']
- Q: What are the elements of the atoms of TR144_8_19?
- SQL: SELECT DISTINCT T2.element 
FROM connected AS T1 
INNER JOIN atom AS T2 ON T2.atom_id IN (T1.atom_id, T1.atom_id2)
WHERE T1.bond_id = 'TR144_8_19'

## qwen2_5_coder_1_5b q278 toxicology [alt_cross_table] removed=bond.molecule_id (TEXT)
- rows=9156 pk=False cross=[{'column': 'atom.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}, {'column': 'molecule.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}] fk=['bond.molecule_id->molecule.molecule_id']
- Q: How many of the single bond type molecules are non-carcinogenic?
- SQL: SELECT COUNT(DISTINCT T2.molecule_id) FROM bond AS T1 INNER JOIN molecule AS T2 ON T1.molecule_id = T2.molecule_id WHERE T2.label = '-' AND T1.bond_type = '-'

## qwen2_5_coder_1_5b q279 toxicology [no_alt] removed=molecule.label (TEXT)
- rows=343 pk=False cross=[] fk=[]
- Q: What is the label for bond ID TR001_10_11?
- SQL: SELECT T2.label FROM bond AS T1 INNER JOIN molecule AS T2 ON T1.molecule_id = T2.molecule_id WHERE T1.bond_id = 'TR001_10_11'

## qwen2_5_coder_1_5b q299 toxicology [alt_cross_table] removed=molecule.molecule_id (TEXT)
- rows=343 pk=True cross=[{'column': 'atom.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}, {'column': 'bond.molecule_id', 'overlap': 1.0, 'types': ['TEXT', 'TEXT']}] fk=['atom.molecule_id->molecule.molecule_id', 'bond.molecule_id->molecule.molecule_id']
- Q: Is molecule TR124 carcinogenic?
- SQL: SELECT T.label FROM molecule AS T WHERE T.molecule_id = 'TR124'

## qwen2_5_coder_1_5b q321 toxicology [alt_cross_table] removed=connected.atom_id2 (TEXT)
- rows=18312 pk=True cross=[] fk=['connected.atom_id2->atom.atom_id']
- Q: What is the molecule of atom id "TR000_2" and atom id 2 "TR000_4"?
- SQL: SELECT T1.molecule_id FROM bond AS T1 INNER JOIN connected AS T2 ON T1.bond_id = T2.bond_id WHERE T2.atom_id = 'TR000_2' AND T2.atom_id2 = 'TR000_4'

## qwen2_5_coder_1_5b q342 card_games [no_alt] removed=cards.convertedManaCost (REAL)
- rows=56822 pk=False cross=[] fk=[]
- Q: List the card names with value that cost more converted mana.
- SQL: SELECT DISTINCT name FROM cards WHERE ConvertedManaCost = (SELECT MAX(ConvertedManaCost) FROM cards)

## qwen2_5_coder_1_5b q348 card_games [alt_cross_table] removed=rulings.uuid (TEXT)
- rows=87769 pk=False cross=[{'column': 'legalities.uuid', 'overlap': 0.462, 'types': ['TEXT', 'TEXT']}, {'column': 'cards.uuid', 'overlap': 0.46, 'types': ['TEXT', 'TEXT']}, {'column': 'foreign_data.uuid', 'overlap': 0.353, 'types': ['TEXT', 'TEXT']}] fk=['rulings.uuid->cards.uuid']
- Q: Describe the information about rulings for card named 'Sublime Epiphany' with number 74s.
- SQL: SELECT T2.text FROM cards AS T1 INNER JOIN rulings AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Sublime Epiphany' AND T1.number = '74s'

## qwen2_5_coder_1_5b q358 card_games [no_alt] removed=cards.borderColor (TEXT)
- rows=56822 pk=False cross=[] fk=[]
- Q: What is the border color of card "Ancestor's Chosen"?
- SQL: SELECT DISTINCT borderColor FROM cards WHERE name = 'Ancestor''s Chosen'

## qwen2_5_coder_1_5b q366 card_games [no_alt] removed=legalities.format (TEXT)
- rows=427907 pk=False cross=[] fk=[]
- Q: What is the rule of playing card "Benalish Knight"?
- SQL: SELECT T2.format FROM cards AS T1 INNER JOIN legalities AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Benalish Knight'

## qwen2_5_coder_1_5b q378 card_games [no_alt] removed=cards.cardKingdomId (TEXT)
- rows=56822 pk=False cross=[] fk=[]
- Q: What are the foiled cards that are incredibly powerful when paired with non foiled cards? List the IDs.
- SQL: SELECT id FROM cards WHERE cardKingdomId IS NOT NULL AND cardKingdomFoilId IS NOT NULL

## qwen2_5_coder_1_5b q385 card_games [no_alt] removed=rulings.text (TEXT)
- rows=87769 pk=False cross=[{'column': 'cards.text', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}, {'column': 'foreign_data.text', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: Write down the ruling of Beacon of Immortality.
- SQL: SELECT T2.text FROM cards AS T1 INNER JOIN rulings AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Beacon of Immortality'

## qwen2_5_coder_1_5b q404 card_games [no_alt] removed=set_translations.language (TEXT)
- rows=1210 pk=False cross=[{'column': 'foreign_data.language', 'overlap': 0.625, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: Indicates the name of all the languages into which the set whose number of cards is 309 is translated.
- SQL: SELECT T2.language FROM sets AS T1 INNER JOIN set_translations AS T2 ON T1.code = T2.setCode WHERE T1.baseSetSize = 309

## qwen2_5_coder_1_5b q424 card_games [no_alt] removed=cards.isTextless (INTEGER)
- rows=56822 pk=False cross=[] fk=[]
- Q: What proportion of cards do not have a text box with a normal layout?
- SQL: SELECT CAST(SUM(CASE WHEN isTextless = 1 AND layout = 'normal' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*)
FROM cards;

## qwen2_5_coder_1_5b q425 card_games [no_alt] removed=cards.subtypes (TEXT)
- rows=56822 pk=False cross=[] fk=[]
- Q: What are the card numbers that don't have multiple faces on a single card and have the subtypes Angel and Wizard?
- SQL: SELECT id FROM cards WHERE subtypes = 'Angel,Wizard' AND side IS NULL

## qwen2_5_coder_1_5b q428 card_games [alt_cross_table] removed=sets.code (TEXT)
- rows=551 pk=False cross=[] fk=['set_translations.setCode->sets.code']
- Q: What is the name of set number 5 and its translation?
- SQL: SELECT T1.name, T2.translation FROM sets AS T1 INNER JOIN set_translations AS T2 ON T1.code = T2.setCode WHERE T2.id = 5 GROUP BY T1.name, T2.translation

## qwen2_5_coder_1_5b q455 card_games [no_alt] removed=cards.isPromo (INTEGER)
- rows=56822 pk=False cross=[] fk=[]
- Q: Which of the cards that are a promotional painting have multiple faces on the same card? Please list their names.
- SQL: SELECT DISTINCT name FROM cards WHERE isPromo = 1 AND side IS NOT NULL

## qwen2_5_coder_1_5b q470 card_games [no_alt] removed=cards.setCode (TEXT)
- rows=56822 pk=False cross=[{'column': 'set_translations.setCode', 'overlap': 0.226, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: When was the set of cards with "Ancestor's Chosen" released?
- SQL: SELECT DISTINCT T2.releaseDate FROM cards AS T1 INNER JOIN sets AS T2 ON T2.code = T1.setCode WHERE T1.name = 'Ancestor''s Chosen'

## qwen2_5_coder_1_5b q516 card_games [no_alt] removed=cards.artist (TEXT)
- rows=56822 pk=False cross=[] fk=[]
- Q: How many cards did Volkan BaÇµa illustrated whose foreign language is in French?
- SQL: SELECT COUNT(T1.id) FROM cards AS T1 INNER JOIN foreign_data AS T2 ON T2.uuid = T1.uuid WHERE T1.artist = 'Volkan Baǵa' AND T2.language = 'French'

## qwen2_5_coder_1_5b q527 card_games [no_alt] removed=rulings.text (TEXT)
- rows=87769 pk=False cross=[{'column': 'cards.text', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}, {'column': 'foreign_data.text', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: What are the rulings for the card named and designed by Kev Walker? List them in descending order of dates.
- SQL: SELECT T2.text FROM cards AS T1 INNER JOIN rulings AS T2 ON T2.uuid = T1.uuid WHERE T1.artist = 'Kev Walker' ORDER BY T2.date DESC

## qwen2_5_coder_1_5b q537 codebase_community [alt_cross_table] removed=posts.OwnerUserId (INTEGER)
- rows=91966 pk=False cross=[] fk=['posts.OwnerUserId->users.Id']
- Q: How many posts does the user csgillespie own?
- SQL: SELECT COUNT(T1.id) FROM posts AS T1 INNER JOIN users AS T2 ON T1.OwnerUserId = T2.Id WHERE T2.DisplayName = 'csgillespie'

## qwen2_5_coder_1_5b q562 codebase_community [alt_cross_table] removed=posts.Id (INTEGER)
- rows=91966 pk=True cross=[{'column': 'badges.Id', 'overlap': 0.597, 'types': ['INTEGER', 'INTEGER']}, {'column': 'comments.Id', 'overlap': 0.385, 'types': ['INTEGER', 'INTEGER']}, {'column': 'votes.Id', 'overlap': 0.325, 'types': ['INTEGER', 'INTEGER']}] fk=['comments.PostId->posts.Id', 'postHistory.PostId->posts.Id', 'postLinks.RelatedPostId->posts.Id', 'postLinks.PostId->posts.Id', 'posts.ParentId->posts.Id', 'tags.ExcerptPostId->posts.Id', 'votes.PostId->posts.Id']
- Q: For the post which got 1910 view counts, how many comments does it get?
- SQL: SELECT COUNT(T1.Id) FROM posts AS T1 INNER JOIN comments AS T2 ON T1.Id = T2.PostId WHERE T1.ViewCount = 1910

## qwen2_5_coder_1_5b q574 codebase_community [no_alt] removed=users.WebsiteUrl (TEXT)
- rows=40325 pk=False cross=[] fk=[]
- Q: Which user has the website URL listed at 'http://stackoverflow.com'
- SQL: SELECT DisplayName FROM users WHERE WebsiteUrl = 'http://stackoverflow.com'

## qwen2_5_coder_1_5b q579 codebase_community [alt_cross_table] removed=comments.PostId (INTEGER)
- rows=174285 pk=False cross=[{'column': 'postHistory.PostId', 'overlap': 0.581, 'types': ['INTEGER', 'INTEGER']}, {'column': 'postLinks.PostId', 'overlap': 0.108, 'types': ['INTEGER', 'INTEGER']}, {'column': 'votes.PostId', 'overlap': 0.096, 'types': ['INTEGER', 'INTEGER']}] fk=['comments.PostId->posts.Id']
- Q: Write all comments made on the post titled 'How does gentle boosting differ from AdaBoost?'
- SQL: SELECT T1.Text FROM comments AS T1 INNER JOIN posts AS T2 ON T1.PostId = T2.Id WHERE T2.Title = 'How does gentle boosting differ from AdaBoost?'

## qwen2_5_coder_1_5b q616 codebase_community [no_alt] removed=comments.Score (INTEGER)
- rows=174285 pk=False cross=[{'column': 'posts.Score', 'overlap': 0.277, 'types': ['INTEGER', 'INTEGER']}] fk=[]
- Q: What is the comment's rating score of the post which was created on 7/19/2010 7:19:56 PM
- SQL: SELECT T1.Score FROM comments AS T1 INNER JOIN posts AS T2 ON T1.PostId = T2.Id WHERE T1.CreationDate = '2010-07-19 19:19:56.0'

## qwen2_5_coder_1_5b q629 codebase_community [no_alt] removed=votes.CreationDate (DATE)
- rows=38930 pk=False cross=[{'column': 'comments.CreationDate', 'overlap': 0.0, 'types': ['DATE', 'DATETIME']}, {'column': 'postHistory.CreationDate', 'overlap': 0.0, 'types': ['DATE', 'DATETIME']}, {'column': 'postLinks.CreationDate', 'overlap': 0.0, 'types': ['DATE', 'DATETIME']}] fk=[]
- Q: Calculate the ratio of votes in 2010 and 2011.
- SQL: SELECT CAST(SUM(IIF(STRFTIME('%Y', CreationDate) = '2010', 1, 0)) AS REAL) / NULLIF(SUM(IIF(STRFTIME('%Y', CreationDate) = '2011', 1, 0)), 0) FROM votes

## qwen2_5_coder_1_5b q636 codebase_community [alt_cross_table] removed=comments.PostId (INTEGER)
- rows=174285 pk=False cross=[{'column': 'postHistory.PostId', 'overlap': 0.581, 'types': ['INTEGER', 'INTEGER']}, {'column': 'postLinks.PostId', 'overlap': 0.108, 'types': ['INTEGER', 'INTEGER']}, {'column': 'votes.PostId', 'overlap': 0.096, 'types': ['INTEGER', 'INTEGER']}] fk=['comments.PostId->posts.Id']
- Q: How many negative comments did Neil McGuigan get in his posts?
- SQL: SELECT COUNT(T3.Id) FROM users AS T1 INNER JOIN posts AS T2 ON T1.Id = T2.OwnerUserId INNER JOIN comments AS T3 ON T2.Id = T3.PostId WHERE T1.DisplayName = 'Neil McGuigan' AND T3.Score < 60

## qwen2_5_coder_1_5b q653 codebase_community [alt_cross_table] removed=posts.OwnerUserId (INTEGER)
- rows=91966 pk=False cross=[] fk=['posts.OwnerUserId->users.Id']
- Q: What is the owner's display name of the most popular post?
- SQL: SELECT DisplayName FROM users WHERE Id = ( SELECT OwnerUserId FROM posts ORDER BY ViewCount DESC LIMIT 1 )

## qwen2_5_coder_1_5b q671 codebase_community [alt_cross_table] removed=badges.UserId (INTEGER)
- rows=79851 pk=False cross=[{'column': 'postHistory.UserId', 'overlap': 0.709, 'types': ['INTEGER', 'INTEGER']}, {'column': 'comments.UserId', 'overlap': 0.475, 'types': ['INTEGER', 'INTEGER']}, {'column': 'votes.UserId', 'overlap': 0.019, 'types': ['INTEGER', 'INTEGER']}] fk=['badges.UserId->users.Id']
- Q: What is the display name of the user who acquired the first Autobiographer badge?
- SQL: SELECT T1.DisplayName 
FROM users AS T1 
INNER JOIN badges AS T2 ON T1.Id = T2.UserId 
WHERE T2.`Name` = 'Autobiographer' 
ORDER BY T2.Date ASC, T2.Id ASC 
LIMIT 1;

## qwen2_5_coder_1_5b q695 codebase_community [no_alt] removed=badges.Name (TEXT)
- rows=79851 pk=False cross=[] fk=[]
- Q: How many users were awarded with 'Citizen Patrol' badge?
- SQL: SELECT COUNT(DISTINCT UserId) FROM badges WHERE Name = 'Citizen Patrol'

## qwen2_5_coder_1_5b q698 codebase_community [no_alt] removed=posts.AnswerCount (INTEGER)
- rows=91966 pk=False cross=[] fk=[]
- Q: How many comments and answers were left by the users on the post with the title 'Clustering 1D data'?
- SQL: SELECT CommentCount, AnswerCount FROM posts WHERE Title = 'Clustering 1D data';

## qwen2_5_coder_1_5b q707 codebase_community [alt_cross_table] removed=posts.Id (INTEGER)
- rows=91966 pk=True cross=[{'column': 'badges.Id', 'overlap': 0.597, 'types': ['INTEGER', 'INTEGER']}, {'column': 'comments.Id', 'overlap': 0.385, 'types': ['INTEGER', 'INTEGER']}, {'column': 'votes.Id', 'overlap': 0.325, 'types': ['INTEGER', 'INTEGER']}] fk=['comments.PostId->posts.Id', 'postHistory.PostId->posts.Id', 'postLinks.RelatedPostId->posts.Id', 'postLinks.PostId->posts.Id', 'posts.ParentId->posts.Id', 'tags.ExcerptPostId->posts.Id', 'votes.PostId->posts.Id']
- Q: Among the posts with views ranging from 100 to 150, what is the comment with the highest score?
- SQL: SELECT Text FROM comments WHERE PostId IN ( SELECT Id FROM posts WHERE ViewCount BETWEEN 100 AND 150 ) ORDER BY Score DESC LIMIT 1

## qwen2_5_coder_1_5b q708 codebase_community [no_alt] removed=comments.Text (TEXT)
- rows=174285 pk=False cross=[{'column': 'postHistory.Text', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: List the creation date and age of the user that commented with webiste.
- SQL: SELECT T2.CreationDate, T2.Age FROM comments AS T1 INNER JOIN users AS T2 ON T1.UserId = T2.Id WHERE T1.text LIKE '%http://%'

## qwen2_5_coder_1_5b q710 codebase_community [alt_cross_table] removed=comments.PostId (INTEGER)
- rows=174285 pk=False cross=[{'column': 'postHistory.PostId', 'overlap': 0.581, 'types': ['INTEGER', 'INTEGER']}, {'column': 'postLinks.PostId', 'overlap': 0.108, 'types': ['INTEGER', 'INTEGER']}, {'column': 'votes.PostId', 'overlap': 0.096, 'types': ['INTEGER', 'INTEGER']}] fk=['comments.PostId->posts.Id']
- Q: In posts with 1 comment, how many of the comments have 0 score?
- SQL: SELECT COUNT(T1.id)
FROM comments AS T1
INNER JOIN posts AS T2 ON T1.PostId = T2.Id
WHERE T2.CommentCount = 1 AND T1.Score = 0;

## qwen2_5_coder_1_5b q712 codebase_community [no_alt] removed=comments.Text (TEXT)
- rows=174285 pk=False cross=[{'column': 'postHistory.Text', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: What is the post ID and the comments commented in the post titled by "Group differences on a five point Likert item"?
- SQL: SELECT T2.Id, T1.Text FROM comments AS T1 INNER JOIN posts AS T2 ON T1.PostId = T2.Id WHERE T2.Title = 'Group differences on a five point Likert item'

## qwen2_5_coder_1_5b q714 codebase_community [alt_cross_table] removed=comments.UserId (INTEGER)
- rows=174285 pk=False cross=[{'column': 'postHistory.UserId', 'overlap': 0.575, 'types': ['INTEGER', 'INTEGER']}, {'column': 'badges.UserId', 'overlap': 0.475, 'types': ['INTEGER', 'INTEGER']}, {'column': 'votes.UserId', 'overlap': 0.026, 'types': ['INTEGER', 'INTEGER']}] fk=['comments.UserId->users.Id']
- Q: List the comments commented by the user with a username of Harvey Motulsky.
- SQL: SELECT T1.Text FROM comments AS T1 INNER JOIN users AS T2 ON T1.UserId = T2.Id WHERE T2.DisplayName = 'Harvey Motulsky'

## qwen2_5_coder_1_5b q724 superhero [no_alt] removed=superhero.superhero_name (TEXT)
- rows=750 pk=False cross=[] fk=[]
- Q: Please list the superhero names of all the superheroes that have blue eyes and blond hair.
- SQL: SELECT T1.superhero_name FROM superhero AS T1 INNER JOIN colour AS T2 ON T1.eye_colour_id = T2.id INNER JOIN colour AS T3 ON T1.hair_colour_id = T3.id WHERE T2.colour = 'Blue' AND T3.colour = 'Blond'

## qwen2_5_coder_1_5b q745 superhero [alt_cross_table] removed=publisher.id (INTEGER)
- rows=25 pk=True cross=[{'column': 'colour.id', 'overlap': 0.714, 'types': ['INTEGER', 'INTEGER']}, {'column': 'race.id', 'overlap': 0.41, 'types': ['INTEGER', 'INTEGER']}, {'column': 'attribute.id', 'overlap': 0.24, 'types': ['INTEGER', 'INTEGER']}] fk=['superhero.publisher_id->publisher.id']
- Q: Give the publisher ID of Star Trek.
- SQL: SELECT id FROM publisher WHERE publisher_name = 'Star Trek'

## qwen2_5_coder_1_5b q752 superhero [no_alt] removed=superhero.superhero_name (TEXT)
- rows=750 pk=False cross=[] fk=[]
- Q: Give the name of the alien superheroes.
- SQL: SELECT T1.superhero_name FROM superhero AS T1 INNER JOIN race AS T2 ON T1.race_id = T2.id WHERE T2.race = 'Alien'

## qwen2_5_coder_1_5b q755 superhero [alt_cross_table] removed=race.id (INTEGER)
- rows=61 pk=True cross=[{'column': 'colour.id', 'overlap': 0.574, 'types': ['INTEGER', 'INTEGER']}, {'column': 'publisher.id', 'overlap': 0.41, 'types': ['INTEGER', 'INTEGER']}, {'column': 'superpower.id', 'overlap': 0.365, 'types': ['INTEGER', 'INTEGER']}] fk=['superhero.race_id->race.id']
- Q: List down at least five full name of Demi-God superheroes.
- SQL: SELECT T1.full_name FROM superhero AS T1 INNER JOIN race AS T2 ON T1.race_id = T2.id WHERE T2.race = 'Demi-God'

## qwen2_5_coder_1_5b q760 superhero [no_alt] removed=superhero.height_cm (INTEGER)
- rows=750 pk=False cross=[] fk=[]
- Q: In superheroes with height between 150 to 180, what is the percentage of heroes published by Marvel Comics?
- SQL: SELECT CAST(COUNT(CASE WHEN T2.publisher_name = 'Marvel Comics' THEN 1 ELSE NULL END) AS REAL) * 100 / COUNT(T1.id) FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T1.height_cm BETWEEN 150 AND 180

## qwen2_5_coder_1_5b q765 superhero [no_alt] removed=superpower.power_name (TEXT)
- rows=167 pk=False cross=[] fk=[]
- Q: How many heroes have stealth power?
- SQL: SELECT COUNT(T1.hero_id) FROM hero_power AS T1 INNER JOIN superpower AS T2 ON T1.power_id = T2.id WHERE T2.power_name = 'Stealth'

## qwen2_5_coder_1_5b q767 superhero [alt_cross_table] removed=superhero.skin_colour_id (INTEGER)
- rows=750 pk=False cross=[] fk=['superhero.skin_colour_id->colour.id']
- Q: What is the proportion of superheroes with no skin colour?
- SQL: SELECT CAST(SUM(CASE WHEN skin_colour_id = 1 THEN 1 ELSE 0 END) AS REAL) / COUNT(*) FROM superhero

## qwen2_5_coder_1_5b q772 superhero [no_alt] removed=gender.gender (TEXT)
- rows=3 pk=False cross=[] fk=[]
- Q: List the eyes, hair and skin colour of all female superheroes published by Dark Horse Comics.
- SQL: SELECT T1.eye_colour_id, T1.hair_colour_id, T1.skin_colour_id FROM superhero AS T1 INNER JOIN publisher AS T2 ON T2.id = T1.publisher_id INNER JOIN gender AS T3 ON T3.id = T1.gender_id WHERE T2.publisher_name = 'Dark Horse Comics' AND T3.gender = 'Female'

## qwen2_5_coder_1_5b q784 superhero [alt_cross_table] removed=race.id (INTEGER)
- rows=61 pk=True cross=[{'column': 'colour.id', 'overlap': 0.574, 'types': ['INTEGER', 'INTEGER']}, {'column': 'publisher.id', 'overlap': 0.41, 'types': ['INTEGER', 'INTEGER']}, {'column': 'superpower.id', 'overlap': 0.365, 'types': ['INTEGER', 'INTEGER']}] fk=['superhero.race_id->race.id']
- Q: Provide the full names of vampire heroes.
- SQL: SELECT T1.full_name FROM superhero AS T1 INNER JOIN race AS T2 ON T1.race_id = T2.id WHERE T2.race = 'Vampire'

## qwen2_5_coder_1_5b q793 superhero [alt_cross_table] removed=superhero.gender_id (INTEGER)
- rows=750 pk=False cross=[] fk=['superhero.gender_id->gender.id']
- Q: Among the superheroes with the race of god/eternal, how many of them are male
- SQL: SELECT COUNT(*) FROM superhero AS T1 INNER JOIN race AS T2 ON T1.race_id = T2.id INNER JOIN gender AS T3 ON T3.id = T1.gender_id WHERE T1.race_id = 21 AND T1.gender_id = 1

## qwen2_5_coder_1_5b q798 superhero [no_alt] removed=publisher.publisher_name (TEXT)
- rows=25 pk=False cross=[] fk=[]
- Q: What is the publisher for Hawkman, Karate Kid and Speedy?
- SQL: SELECT T2.publisher_name FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T1.superhero_name IN ('Hawkman', 'Karate Kid', 'Speedy')

## qwen2_5_coder_1_5b q821 superhero [no_alt] removed=superpower.power_name (TEXT)
- rows=167 pk=False cross=[] fk=[]
- Q: List down Ajax's superpowers.
- SQL: SELECT T3.power_name FROM superhero AS T1 INNER JOIN hero_power AS T2 ON T1.id = T2.hero_id INNER JOIN superpower AS T3 ON T2.power_id = T3.id WHERE T1.superhero_name = 'Ajax'

## qwen2_5_coder_1_5b q826 superhero [no_alt] removed=superhero.superhero_name (TEXT)
- rows=750 pk=False cross=[] fk=[]
- Q: Identify the heaviest superhero in DC Comics.
- SQL: SELECT T1.superhero_name FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T2.publisher_name = 'DC Comics' ORDER BY T1.weight_kg DESC LIMIT 1

## qwen2_5_coder_1_5b q832 superhero [no_alt] removed=superhero.superhero_name (TEXT)
- rows=750 pk=False cross=[] fk=[]
- Q: Name the tallest superhero.
- SQL: SELECT superhero_name FROM superhero ORDER BY height_cm DESC, superhero_name ASC LIMIT 1

## qwen2_5_coder_1_5b q833 superhero [no_alt] removed=superhero.superhero_name (TEXT)
- rows=750 pk=False cross=[] fk=[]
- Q: Name the superhero, otherwise known as Charles Chandler.
- SQL: SELECT superhero_name FROM superhero WHERE full_name = 'Charles Chandler'

## qwen2_5_coder_1_5b q859 formula_1 [alt_cross_table] removed=qualifying.driverId (INTEGER)
- rows=6967 pk=False cross=[{'column': 'lapTimes.driverId', 'overlap': 0.789, 'types': ['INTEGER', 'INTEGER']}, {'column': 'pitStops.driverId', 'overlap': 0.358, 'types': ['INTEGER', 'INTEGER']}, {'column': 'drivers.driverId', 'overlap': 0.18, 'types': ['INTEGER', 'INTEGER']}] fk=['qualifying.driverId->drivers.driverId']
- Q: What's Bruno Senna's Q1 result in the qualifying race No. 354?
- SQL: SELECT T1.q1 FROM qualifying AS T1 INNER JOIN drivers AS T2 ON T2.driverId = T1.driverId WHERE T1.raceId = 354 AND T2.forename = 'Bruno' AND T2.surname = 'Senna'

## qwen2_5_coder_1_5b q863 formula_1 [alt_cross_table] removed=seasons.year (INTEGER)
- rows=68 pk=True cross=[{'column': 'races.year', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=['races.year->seasons.year']
- Q: Show me the season page of year when the race No. 901 took place.
- SQL: SELECT T2.url FROM races AS T1 INNER JOIN seasons AS T2 ON T2.year = T1.year WHERE T1.raceId = 901

## qwen2_5_coder_1_5b q868 formula_1 [alt_cross_table] removed=races.circuitId (INTEGER)
- rows=954 pk=False cross=[{'column': 'circuits.circuitId', 'overlap': 0.986, 'types': ['INTEGER', 'INTEGER']}] fk=['races.circuitId->circuits.circuitId']
- Q: Where is Malaysian Grand Prix held? Give the location coordinates.
- SQL: SELECT DISTINCT T1.lat, T1.lng FROM circuits AS T1 INNER JOIN races AS T2 ON T2.circuitID = T1.circuitId WHERE T2.name = 'Malaysian Grand Prix'

## qwen2_5_coder_1_5b q920 formula_1 [no_alt] removed=circuits.name (TEXT)
- rows=72 pk=False cross=[{'column': 'sqlite_sequence.name', 'overlap': 0.0, 'types': ['TEXT', '']}, {'column': 'constructors.name', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}, {'column': 'races.name', 'overlap': 0.0, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: Please list all the years that Silverstone Circuit was used in a Formula_1 race.
- SQL: SELECT DISTINCT T2.year FROM circuits AS T1 INNER JOIN races AS T2 ON T2.circuitID = T1.circuitId WHERE T1.name = 'Silverstone Circuit'

## qwen2_5_coder_1_5b q923 formula_1 [alt_cross_table] removed=races.circuitId (INTEGER)
- rows=954 pk=False cross=[{'column': 'circuits.circuitId', 'overlap': 0.986, 'types': ['INTEGER', 'INTEGER']}] fk=['races.circuitId->circuits.circuitId']
- Q: How many Formula_1 races took place on the circuits in Italy?
- SQL: SELECT COUNT(T2.circuitId) FROM circuits AS T1 INNER JOIN races AS T2 ON T2.circuitID = T1.circuitId WHERE T1.country = 'Italy'

## qwen2_5_coder_1_5b q927 formula_1 [no_alt] removed=results.fastestLapSpeed (TEXT)
- rows=23179 pk=False cross=[] fk=[]
- Q: Which driver created the fastest lap speed in a Formula_1 race? Please give both his forename and surname.
- SQL: SELECT T1.forename, T1.surname FROM drivers AS T1 INNER JOIN results AS T2 ON T2.driverId = T1.driverId WHERE T2.fastestLapTime IS NOT NULL ORDER BY T2.fastestLapSpeed DESC LIMIT 1

## qwen2_5_coder_1_5b q934 formula_1 [alt_cross_table] removed=races.year (INTEGER)
- rows=954 pk=False cross=[{'column': 'seasons.year', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=['races.year->seasons.year']
- Q: Which driver was in the no. 4 grid formation when starting the race in 1989's Australian Grand Prix? Please give his forename and surname.
- SQL: SELECT T3.forename, T3.surname FROM races AS T1 INNER JOIN results AS T2 ON T2.raceId = T1.raceId INNER JOIN drivers AS T3 ON T3.driverId = T2.driverId WHERE T2.grid = 4 AND T1.name = 'Australian Grand Prix' AND T1.year = 1989

## qwen2_5_coder_1_5b q961 formula_1 [alt_cross_table] removed=results.raceId (INTEGER)
- rows=23179 pk=False cross=[{'column': 'races.raceId', 'overlap': 0.994, 'types': ['INTEGER', 'INTEGER']}, {'column': 'driverStandings.raceId', 'overlap': 0.977, 'types': ['INTEGER', 'INTEGER']}, {'column': 'constructorResults.raceId', 'overlap': 0.912, 'types': ['INTEGER', 'INTEGER']}] fk=['results.raceId->races.raceId']
- Q: Which race has the shortest actual finishing time? Please give the name and year.
- SQL: SELECT T1.name, T1.year FROM races AS T1 INNER JOIN results AS T2 on T1.raceId = T2.raceId WHERE T2.milliseconds IS NOT NULL ORDER BY T2.milliseconds LIMIT 1

## qwen2_5_coder_1_5b q965 formula_1 [alt_cross_table] removed=races.year (INTEGER)
- rows=954 pk=False cross=[{'column': 'seasons.year', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=['races.year->seasons.year']
- Q: List out the Id number of races which were hold in 2009.
- SQL: SELECT raceId FROM races WHERE year = 2009

## qwen2_5_coder_1_5b q969 formula_1 [no_alt] removed=drivers.nationality (TEXT)
- rows=840 pk=False cross=[{'column': 'constructors.nationality', 'overlap': 0.477, 'types': ['TEXT', 'TEXT']}] fk=[]
- Q: How many British drivers who were born in 1980?
- SQL: SELECT COUNT(driverId) FROM drivers WHERE nationality = 'British' AND STRFTIME('%Y', dob) = '1980'

## qwen2_5_coder_1_5b q972 formula_1 [no_alt] removed=results.fastestLapTime (TEXT)
- rows=23179 pk=False cross=[] fk=[]
- Q: Which drivers who were born in 1971 and has the fastest lap time on the race? Give id and code of these drivers.
- SQL: SELECT DISTINCT T2.driverId, T2.code FROM results AS T1 INNER JOIN drivers AS T2 on T1.driverId = T2.driverId WHERE STRFTIME('%Y', T2.dob) = '1971' AND T1.fastestLapTime IS NOT NULL

## qwen2_5_coder_1_5b q987 formula_1 [no_alt] removed=results.rank (INTEGER)
- rows=23179 pk=False cross=[] fk=[]
- Q: What is the average fastest lap time of the top 10 drivers in the 2006 United States Grand Prix?
- SQL: SELECT AVG(T1.fastestLapTime) FROM results AS T1 INNER JOIN races AS T2 on T1.raceId = T2.raceId WHERE T1.rank < 11 AND T2.year = 2006 AND T2.name = 'United States Grand Prix'

## qwen2_5_coder_1_5b q1001 formula_1 [alt_cross_table] removed=qualifying.raceId (INTEGER)
- rows=6967 pk=False cross=[{'column': 'lapTimes.raceId', 'overlap': 0.719, 'types': ['INTEGER', 'INTEGER']}, {'column': 'pitStops.raceId', 'overlap': 0.389, 'types': ['INTEGER', 'INTEGER']}, {'column': 'constructorResults.raceId', 'overlap': 0.352, 'types': ['INTEGER', 'INTEGER']}] fk=['qualifying.raceId->races.raceId']
- Q: What is full name of the racer who ranked 1st in the 3rd qualifying race held in the Marina Bay Street Circuit in 2008?
- SQL: SELECT T2.forename, T2.surname FROM qualifying AS T1 INNER JOIN drivers AS T2 on T1.driverId = T2.driverId INNER JOIN races AS T3 ON T1.raceid = T3.raceid WHERE q3 IS NOT NULL AND T3.year = 2008 AND T3.circuitId IN ( SELECT circuitId FROM circuits WHERE name = 'Marina Bay Street Circuit' ) ORDER BY CAST(SUBSTR(q3, 1, INSTR(q3, ':') - 1) AS INTEGER) * 60 + CAST(SUBSTR(q3, INSTR(q3, ':') + 1, INSTR(q3, '.') - INSTR(q3, ':') - 1) AS REAL) + CAST(SUBSTR(q3, INSTR(q3, '.') + 1) AS REAL) / 1000 ASC LIMIT 1

## qwen2_5_coder_1_5b q1019 formula_1 [alt_cross_table] removed=races.circuitId (INTEGER)
- rows=954 pk=False cross=[{'column': 'circuits.circuitId', 'overlap': 0.986, 'types': ['INTEGER', 'INTEGER']}] fk=['races.circuitId->circuits.circuitId']
- Q: What is the average lap time in milliseconds of all the lap records set on the various circuits in Italy?
- SQL: SELECT AVG(T1.milliseconds) 
FROM lapTimes AS T1 
INNER JOIN races AS T2 ON T1.raceId = T2.raceId 
INNER JOIN circuits AS T3 ON T2.circuitId = T3.circuitId 
WHERE T3.country = 'Italy'

## qwen2_5_coder_1_5b q1020 european_football_2 [alt_cross_table] removed=Player_Attributes.player_api_id (INTEGER)
- rows=183978 pk=False cross=[{'column': 'Player.player_api_id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=['Player_Attributes.player_api_id->Player.player_api_id']
- Q: Which player has the highest overall rating? Indicate the player's api id.
- SQL: SELECT player_api_id FROM Player_Attributes ORDER BY overall_rating DESC LIMIT 1

## qwen2_5_coder_1_5b q1044 european_football_2 [no_alt] removed=Player.birthday (TEXT)
- rows=11060 pk=False cross=[] fk=[]
- Q: List the football players with a birthyear of 1970 and a birthmonth of October.
- SQL: SELECT player_name FROM Player WHERE SUBSTR(birthday, 1, 7) = '1970-10'

## qwen2_5_coder_1_5b q1050 european_football_2 [no_alt] removed=Player_Attributes.preferred_foot (TEXT)
- rows=183978 pk=False cross=[] fk=[]
- Q: What is the preferred foot when attacking of the youngest football player?
- SQL: SELECT t2.preferred_foot FROM Player AS t1 INNER JOIN Player_Attributes AS t2 ON t1.player_api_id = t2.player_api_id ORDER BY t1.birthday DESC LIMIT 1

## qwen2_5_coder_1_5b q1066 european_football_2 [alt_cross_table] removed=Team.team_api_id (INTEGER)
- rows=299 pk=False cross=[{'column': 'Team_Attributes.team_api_id', 'overlap': 0.963, 'types': ['INTEGER', 'INTEGER']}] fk=['Team_Attributes.team_api_id->Team.team_api_id', 'Match.away_team_api_id->Team.team_api_id', 'Match.home_team_api_id->Team.team_api_id']
- Q: What is the passing class of CLB team?
- SQL: SELECT t2.buildUpPlayPassingClass 
FROM Team AS t1 
INNER JOIN Team_Attributes AS t2 ON t1.team_api_id = t2.team_api_id 
WHERE t1.team_short_name = 'CLB'
ORDER BY t2.id DESC 
LIMIT 1;

## qwen2_5_coder_1_5b q1101 european_football_2 [alt_cross_table] removed=Match.country_id (INTEGER)
- rows=25979 pk=False cross=[{'column': 'League.country_id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=[]
- Q: What is the average number of goals made by Parma as the away team while playing in Italy?
- SQL: SELECT CAST(SUM(T1.away_team_goal) AS REAL) / COUNT(T1.id) FROM "Match" AS T1 INNER JOIN TEAM AS T2 ON T1.away_team_api_id = T2.team_api_id INNER JOIN Country AS T3 ON T1.country_id = T3.id WHERE T2.team_long_name = 'Parma' AND T3.name = 'Italy'

## qwen2_5_coder_1_5b q1105 european_football_2 [alt_cross_table] removed=Player.player_api_id (INTEGER)
- rows=11060 pk=False cross=[{'column': 'Player_Attributes.player_api_id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=['Player_Attributes.player_api_id->Player.player_api_id', 'Match.away_player_11->Player.player_api_id', 'Match.away_player_10->Player.player_api_id', 'Match.away_player_9->Player.player_api_id', 'Match.away_player_8->Player.player_api_id', 'Match.away_player_7->Player.player_api_id', 'Match.away_player_6->Player.player_api_id', 'Match.away_player_5->Player.player_api_id', 'Match.away_player_4->Player.player_api_id', 'Match.away_player_3->Player.player_api_id', 'Match.away_player_2->Player.player_api_id', 'Match.away_player_1->Player.player_api_id', 'Match.home_player_11->Player.player_api_id', 'Match.home_player_10->Player.player_api_id', 'Match.home_player_9->Player.player_api_id', 'Match.home_player_8->Player.player_api_id', 'Match.home_player_7->Player.player_api_id', 'Match.home_player_6->Player.player_api_id', 'Match.home_player_5->Player.player_api_id', 'Match.home_player_4->Player.player_api_id', 'Match.home_player_3->Player.player_api_id', 'Match.home_player_2->Player.player_api_id', 'Match.home_player_1->Player.player_api_id']
- Q: How was Francesco Migliore's attacking work rate on 2015/5/1?
- SQL: SELECT t2.attacking_work_rate FROM Player AS t1 INNER JOIN Player_Attributes AS t2 ON t1.player_api_id = t2.player_api_id WHERE t2.`date` LIKE '2015-05-01%' AND t1.player_name = 'Francesco Migliore'

## qwen2_5_coder_1_5b q1116 european_football_2 [no_alt] removed=Player.player_name (TEXT)
- rows=11060 pk=False cross=[] fk=[]
- Q: List down the tallest players' name.
- SQL: SELECT player_name FROM (SELECT player_name, height, DENSE_RANK() OVER (ORDER BY height DESC) as rank FROM Player) WHERE rank = 1

## qwen2_5_coder_1_5b q1121 european_football_2 [no_alt] removed=Match.home_team_goal (INTEGER)
- rows=25979 pk=False cross=[] fk=[]
- Q: Calculate the total home team goal scored by home teams whose player 1's age is 30 years old and below.
- SQL: SELECT SUM(t2.home_team_goal) FROM Player AS t1 INNER JOIN Match AS t2 ON t1.player_api_id = t2.home_player_1 WHERE datetime(CURRENT_TIMESTAMP, 'localtime') - datetime(T1.birthday) < 31

## qwen2_5_coder_1_5b q1137 european_football_2 [no_alt] removed=Player_Attributes.id (INTEGER)
- rows=183978 pk=True cross=[{'column': 'Match.id', 'overlap': 0.141, 'types': ['INTEGER', 'INTEGER']}, {'column': 'Player.id', 'overlap': 0.06, 'types': ['INTEGER', 'INTEGER']}, {'column': 'Team_Attributes.id', 'overlap': 0.008, 'types': ['INTEGER', 'INTEGER']}] fk=[]
- Q: What percentage of players have a strength and stamina score of more than 80?
- SQL: SELECT CAST(COUNT(CASE WHEN strength > 80 AND stamina > 80 THEN id ELSE NULL END) AS REAL) * 100 / COUNT(id) FROM Player_Attributes t

## qwen2_5_coder_1_5b q1140 european_football_2 [no_alt] removed=Player_Attributes.sprint_speed (INTEGER)
- rows=183978 pk=False cross=[] fk=[]
- Q: What are Alexis Blin's latest sprint speed, agility, and acceleration scores?
- SQL: SELECT sprint_speed, agility, acceleration FROM Player_Attributes WHERE player_api_id IN ( SELECT player_api_id FROM Player WHERE player_name = 'Alexis Blin' ) ORDER BY date DESC LIMIT 1

## qwen2_5_coder_1_5b q1143 european_football_2 [no_alt] removed=Match.league_id (INTEGER)
- rows=25979 pk=False cross=[] fk=[]
- Q: What was the highest score of the home team in the Netherlands Eredivisie league?
- SQL: SELECT MAX(t2.home_team_goal) FROM League AS t1 INNER JOIN Match AS t2 ON t1.id = t2.league_id WHERE t1.name = 'Netherlands Eredivisie'

## qwen2_5_coder_1_5b q1147 european_football_2 [alt_cross_table] removed=Player_Attributes.player_api_id (INTEGER)
- rows=183978 pk=False cross=[{'column': 'Player.player_api_id', 'overlap': 1.0, 'types': ['INTEGER', 'INTEGER']}] fk=['Player_Attributes.player_api_id->Player.player_api_id']
- Q: Please name one player whose overall strength is the greatest.
- SQL: SELECT t1.player_name FROM Player AS t1 INNER JOIN Player_Attributes AS t2 ON t1.player_api_id = t2.player_api_id WHERE t2.overall_rating = (SELECT MAX(overall_rating) FROM Player_Attributes) ORDER BY t1.player_name LIMIT 1

## qwen2_5_coder_1_5b q1162 thrombosis_prediction [no_alt] removed=Patient.SEX (TEXT)
- rows=1238 pk=False cross=[] fk=[]
- Q: How many female patients who came at the hospital in 1997 was immediately followed at the outpatient clinic?
- SQL: SELECT COUNT(*) FROM Patient WHERE STRFTIME('%Y', Description) = '1997' AND SEX = 'F' AND Admission = '-'

## qwen2_5_coder_1_5b q1208 thrombosis_prediction [alt_cross_table] removed=Laboratory.ID (INTEGER)
- rows=13908 pk=True cross=[{'column': 'Patient.ID', 'overlap': 0.244, 'types': ['INTEGER', 'INTEGER']}, {'column': 'Examination.ID', 'overlap': 0.057, 'types': ['INTEGER', 'INTEGER']}] fk=['Laboratory.ID->Patient.ID']
- Q: Provide IDs for male patients with ALT glutamic pylvic transaminase (GPT) that have history of ALT glutamic pylvic transaminase (GPT) exceed the normal range.
- SQL: SELECT DISTINCT T1.ID FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE T1.SEX = 'M' AND T2.GPT >= 60

## qwen2_5_coder_1_5b q1209 thrombosis_prediction [alt_cross_table] removed=Patient.ID (INTEGER)
- rows=1238 pk=True cross=[{'column': 'Laboratory.ID', 'overlap': 0.244, 'types': ['INTEGER', 'INTEGER']}, {'column': 'Examination.ID', 'overlap': 0.056, 'types': ['INTEGER', 'INTEGER']}] fk=['Examination.ID->Patient.ID', 'Laboratory.ID->Patient.ID']
- Q: Please provide the diagnosis of patients with ALT glutamic pylvic transaminase beyond the normal range by ascending order of their date of birth.
- SQL: SELECT DISTINCT T1.Diagnosis FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE T2.GPT > 60 ORDER BY T1.Birthday ASC

## qwen2_5_coder_1_5b q1210 thrombosis_prediction [no_alt] removed=Laboratory.LDH (INTEGER)
- rows=13908 pk=False cross=[] fk=[]
- Q: What is the average index of the lactate dehydrogenase (LDH) for all patients with lactate dehydrogenase (LDH) within the normal range.
- SQL: SELECT AVG(LDH) FROM Laboratory WHERE LDH < 500

## qwen2_5_coder_1_5b q1253 thrombosis_prediction [no_alt] removed=Laboratory.IGA (INTEGER)
- rows=13908 pk=False cross=[] fk=[]
- Q: For the patient who has the highest Ig A within the normal range, what is his or her diagnosis?
- SQL: SELECT patientData.Diagnosis FROM Patient AS patientData INNER JOIN Laboratory AS labData ON patientData.ID = labData.ID WHERE labData.IGA BETWEEN 80 AND 500 ORDER BY labData.IGA DESC, patientData.ID LIMIT 1

## qwen2_5_coder_1_5b q1264 thrombosis_prediction [no_alt] removed=Laboratory.C4 (INTEGER)
- rows=13908 pk=False cross=[] fk=[]
- Q: Among the patients have blood clots in veins, how many of them have a normal level of complement 4?
- SQL: SELECT COUNT(DISTINCT T1.ID) FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE T2.C4 > 10 AND T1.Diagnosis = 'APS'

## qwen2_5_coder_1_5b q1271 thrombosis_prediction [no_alt] removed=Laboratory.SSA (TEXT)
- rows=13908 pk=False cross=[] fk=[]
- Q: How many patients with a normal anti-SSA came to the hospital before 2000?
- SQL: SELECT COUNT(DISTINCT T1.ID) FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE T2.SSA IN ('negative', '0') AND STRFTIME('%Y', T2.Date) < '2000'

## qwen2_5_coder_1_5b q1312 student_club [alt_cross_table] removed=major.major_id (TEXT)
- rows=113 pk=True cross=[] fk=['member.link_to_major->major.major_id']
- Q: What's Angela Sanders's major?
- SQL: SELECT T2.major_name FROM member AS T1 INNER JOIN major AS T2 ON T1.link_to_major = T2.major_id WHERE T1.first_name = 'Angela' AND T1.last_name = 'Sanders'

## qwen2_5_coder_1_5b q1329 student_club [alt_cross_table] removed=member.zip (INTEGER)
- rows=33 pk=False cross=[] fk=['member.zip->zip_code.zip_code']
- Q: What county did Sherri Ramsey grew up?
- SQL: SELECT T2.county FROM member AS T1 INNER JOIN zip_code AS T2 ON T1.zip = T2.zip_code WHERE T1.first_name = 'Sherri' AND T1.last_name = 'Ramsey'

## qwen2_5_coder_1_5b q1336 student_club [alt_cross_table] removed=major.major_id (TEXT)
- rows=113 pk=True cross=[] fk=['member.link_to_major->major.major_id']
- Q: What department offers the major that Pierce and Guidi took?
- SQL: SELECT T2.department FROM member AS T1 INNER JOIN major AS T2 ON T1.link_to_major = T2.major_id WHERE T1.last_name = 'Pierce' OR T1.last_name = 'Guidi'

## qwen2_5_coder_1_5b q1346 student_club [no_alt] removed=member.phone (TEXT)
- rows=33 pk=False cross=[] fk=[]
- Q: Tell the phone number of "Carlo Jacobs".
- SQL: SELECT phone FROM member WHERE first_name = 'Carlo' AND last_name = 'Jacobs'

## qwen2_5_coder_1_5b q1354 student_club [no_alt] removed=member.position (TEXT)
- rows=33 pk=False cross=[] fk=[]
- Q: State the major name for the Vice President of the club.
- SQL: SELECT T2.major_name FROM member AS T1 INNER JOIN major AS T2 ON T1.link_to_major = T2.major_id WHERE T1.position = 'Vice President'

## qwen2_5_coder_1_5b q1356 student_club [alt_cross_table] removed=member.link_to_major (TEXT)
- rows=33 pk=False cross=[] fk=['member.link_to_major->major.major_id']
- Q: Which department was the President of the club in?
- SQL: SELECT T2.department FROM member AS T1 INNER JOIN major AS T2 ON T1.link_to_major = T2.major_id WHERE T1.position = 'President'

## qwen2_5_coder_1_5b q1362 student_club [no_alt] removed=zip_code.county (TEXT)
- rows=41877 pk=False cross=[] fk=[]
- Q: How many cities are there in Orange County, Virginia?
- SQL: SELECT COUNT(city) FROM zip_code WHERE county = 'Orange County' AND state = 'Virginia'

## qwen2_5_coder_1_5b q1372 student_club [no_alt] removed=member.first_name (TEXT)
- rows=33 pk=False cross=[] fk=[]
- Q: When did the member, Casey Mason, received the income?
- SQL: SELECT T2.date_received FROM member AS T1 INNER JOIN income AS T2 ON T1.member_id = T2.link_to_member WHERE T1.first_name = 'Casey' AND T1.last_name = 'Mason'

## qwen2_5_coder_1_5b q1378 student_club [no_alt] removed=budget.spent (REAL)
- rows=52 pk=False cross=[] fk=[]
- Q: What is the highest amount of budget spend for an event?
- SQL: SELECT MAX(spent) FROM budget

## qwen2_5_coder_1_5b q1413 student_club [alt_cross_table] removed=expense.link_to_member (TEXT)
- rows=32 pk=False cross=[{'column': 'attendance.link_to_member', 'overlap': 0.1, 'types': ['TEXT', 'TEXT']}, {'column': 'income.link_to_member', 'overlap': 0.097, 'types': ['TEXT', 'TEXT']}] fk=['expense.link_to_member->member.member_id']
- Q: Mention the zip code of members who incurred less than 50USD.
- SQL: SELECT T1.zip FROM member AS T1 INNER JOIN expense AS T2 ON T1.member_id = T2.link_to_member WHERE T2.cost < 50

## qwen2_5_coder_1_5b q1440 student_club [alt_cross_table] removed=expense.link_to_member (TEXT)
- rows=32 pk=False cross=[{'column': 'attendance.link_to_member', 'overlap': 0.1, 'types': ['TEXT', 'TEXT']}, {'column': 'income.link_to_member', 'overlap': 0.097, 'types': ['TEXT', 'TEXT']}] fk=['expense.link_to_member->member.member_id']
- Q: List emails of people who paid more than 20 dollars from 9/10/2019 to 11/19/2019.
- SQL: SELECT DISTINCT T1.email
FROM member AS T1
INNER JOIN expense AS T2 ON T1.member_id = T2.link_to_member
WHERE date(SUBSTR(T2.expense_date, 1, 10)) BETWEEN '2019-09-10' AND '2019-11-19'
  AND T2.cost > 20;

## qwen2_5_coder_1_5b q1460 student_club [no_alt] removed=expense.expense_description (TEXT)
- rows=32 pk=False cross=[] fk=[]
- Q: Write the full name of the member who spent money for water, veggie tray and supplies and include the cost of it.
- SQL: SELECT T2.first_name, T2.last_name, T1.cost FROM expense AS T1 INNER JOIN member AS T2 ON T1.link_to_member = T2.member_id WHERE T1.expense_description = 'Water, Veggie tray, supplies'

## qwen2_5_coder_1_5b q1464 student_club [no_alt] removed=income.date_received (TEXT)
- rows=36 pk=False cross=[] fk=[]
- Q: Write the full names of students who received funds on the date of 9/9/2019 and include the amount received.
- SQL: SELECT DISTINCT T1.first_name, T1.last_name, T2.amount 
FROM member AS T1 
INNER JOIN income AS T2 ON T2.link_to_member = T1.member_id 
WHERE T2.date_received = '2019-09-09'

## qwen2_5_coder_1_5b q1465 student_club [no_alt] removed=expense.expense_description (TEXT)
- rows=32 pk=False cross=[] fk=[]
- Q: Which budget category does the expense 'Posters' fall to?
- SQL: SELECT DISTINCT T2.category FROM expense AS T1 INNER JOIN budget AS T2 ON T1.link_to_budget = T2.budget_id WHERE T1.expense_description = 'Posters'

## qwen2_5_coder_1_5b q1470 debit_card_specializing [no_alt] removed=gasstations.Country (TEXT)
- rows=5716 pk=False cross=[] fk=[]
- Q: How many gas stations in CZE has Premium gas?
- SQL: SELECT COUNT(GasStationID) FROM gasstations WHERE Country = 'CZE' AND Segment = 'Premium'

## qwen2_5_coder_1_5b q1474 debit_card_specializing [no_alt] removed=customers.Currency (TEXT)
- rows=32461 pk=False cross=[] fk=[]
- Q: Which customers, paying in CZK, consumed the most gas in 2011?
- SQL: SELECT T1.CustomerID FROM customers AS T1 INNER JOIN yearmonth AS T2 ON T1.CustomerID = T2.CustomerID WHERE T1.Currency = 'CZK' AND T2.Date BETWEEN 201101 AND 201112 GROUP BY T1.CustomerID ORDER BY SUM(T2.Consumption) DESC, T1.CustomerID ASC LIMIT 1

## qwen2_5_coder_1_5b q1493 debit_card_specializing [no_alt] removed=yearmonth.Date (TEXT)
- rows=383282 pk=True cross=[{'column': 'transactions_1k.Date', 'overlap': 0.0, 'types': ['TEXT', 'DATE']}] fk=[]
- Q: In February 2012, what percentage of customers consumed more than 528.3?
- SQL: SELECT CAST(SUM(IIF(Consumption > 528.3, 1, 0)) AS FLOAT) * 100 / COUNT(CustomerID)
FROM yearmonth
WHERE Date = '201202';

## qwen2_5_coder_1_5b q1503 debit_card_specializing [no_alt] removed=customers.Currency (TEXT)
- rows=32461 pk=False cross=[] fk=[]
- Q: Please list the product description of the products bought in transactions in euro.
- SQL: SELECT DISTINCT T3.Description
FROM transactions_1k AS T1 
INNER JOIN customers AS T2 ON T1.CustomerID = T2.CustomerID 
INNER JOIN products AS T3 ON T1.ProductID = T3.ProductID 
WHERE T2.Currency = 'EUR'

## qwen2_5_coder_1_5b q1512 debit_card_specializing [no_alt] removed=transactions_1k.CustomerID (INTEGER)
- rows=1000 pk=False cross=[{'column': 'yearmonth.CustomerID', 'overlap': 0.017, 'types': ['INTEGER', 'INTEGER']}, {'column': 'customers.CustomerID', 'overlap': 0.016, 'types': ['INTEGER', 'INTEGER']}] fk=[]
- Q: Which customer paid the most in 2012/8/25? If there is a tie, list any one customer.
- SQL: SELECT CustomerID FROM transactions_1k WHERE Date = '2012-08-25' GROUP BY CustomerID ORDER BY SUM(Price) DESC, CustomerID ASC LIMIT 1

## qwen2_5_coder_1_5b q1522 debit_card_specializing [no_alt] removed=yearmonth.Consumption (REAL)
- rows=383282 pk=False cross=[] fk=[]
- Q: There's one customer spent 214582.17 in the June of 2013, which currency did he/she use?
- SQL: SELECT T2.Currency FROM yearmonth AS T1 INNER JOIN customers AS T2 ON T1.CustomerID = T2.CustomerID WHERE T1.Date = '201306' AND T1.Consumption = 214582.17

## qwen2_5_coder_1_5b q1523 debit_card_specializing [no_alt] removed=transactions_1k.CardID (INTEGER)
- rows=1000 pk=False cross=[] fk=[]
- Q: Which country was the card owner of No.667467 in?
- SQL: SELECT T2.Country FROM transactions_1k AS T1 INNER JOIN gasstations AS T2 ON T1.GasStationID = T2.GasStationID WHERE T1.CardID = '667467'

## qwen2_5_coder_1_5b q1527 debit_card_specializing [no_alt] removed=transactions_1k.Price (REAL)
- rows=1000 pk=False cross=[] fk=[]
- Q: Which gas station has the highest amount of revenue?
- SQL: SELECT GasStationID FROM transactions_1k GROUP BY GasStationID ORDER BY SUM(Price) DESC LIMIT 1

