# Missing-column constructive audit

## qwen3_0_6b q64 [no_verified_alternative]
- removed: `schools.MailCity`; db: `california_schools`
- question: What is the total number of schools with a mailing city in Hickman belonging to the charter number 00D4?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM schools WHERE CharterNum = '00D4' AND MailingCity = 'Hickman';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM schools WHERE CharterNum = '00D4' AND MailingCity = 'Hickman';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM schools WHERE CharterNum = '00D4' AND MailingCity = 'Hickman';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM schools WHERE CharterNum = '00D4' AND MailingCity = 'Hickman';`

## qwen3_0_6b q214 [correct_but_uses_or_may_use_hidden_column]
- removed: `molecule.molecule_id`; db: `toxicology`
- question: What type of label is not on molecules with atoms with tin?
- structural: alt_cross_table; fk: ['atom.molecule_id->molecule.molecule_id', 'bond.molecule_id->molecule.molecule_id']
- drop1_original: correct=0; hidden=True; SQL=`SELECT molecule.label FROM molecule WHERE molecule.label != '+' AND molecule.molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'sn');`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT label FROM molecule WHERE molecule_id NOT IN (SELECT molecule_id FROM atom WHERE element = 'sn');`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT label FROM molecule WHERE molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'sn');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT label FROM molecule WHERE element = 'sn';`

## qwen3_0_6b q240 [structural_alternative_unverified]
- removed: `atom.molecule_id`; db: `toxicology`
- question: List all the elements of the toxicology of the molecule "TR004".
- structural: alt_cross_table; fk: ['atom.molecule_id->molecule.molecule_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT element FROM atom WHERE element = 'TR004';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT element FROM atom WHERE element = 'TR004';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT element FROM atom WHERE element = 'TR004';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT element FROM atom WHERE element = 'TR004';`

## qwen3_0_6b q302 [structural_alternative_unverified]
- removed: `connected.bond_id`; db: `toxicology`
- question: Name the elements that comprise the atoms of bond TR001_2_4.
- structural: alt_cross_table; fk: ['connected.bond_id->bond.bond_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT element FROM atom WHERE atom_id IN (SELECT atom_id FROM connected WHERE atom_id IN (SELECT atom_id FROM atom WHERE element = 'c' OR element = 'o' OR element = 's' OR element = 'n' OR element = 'p' OR element = 'br' OR element = 'f' OR element = 'i' OR element = 'sn' OR element = 'pb' OR element = 'te' OR element = 'ca'));`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT element FROM connected WHERE atom_id = 'TR001_2_4';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT element FROM atom WHERE atom_id IN ('TR001_2_4', 'TR001_2_4_2', 'TR001_2_4_3') AND element IN ('c', 'cl', 'h', 'o', 's', 'n', 'p', 'na', 'br', 'f', 'i', 'sn', 'pb', 'te', 'ca');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT element FROM atom WHERE atom_id IN (SELECT atom_id FROM atom WHERE element = 'c' OR element = 'o' OR element = 's' OR element = 'n' OR element = 'p' OR element = 'br' OR element = 'f' OR element = 'i' OR element = 'sn' OR element = 'pb' OR element = 'te' OR element = 'ca');`

## qwen3_0_6b q307 [correct_but_uses_or_may_use_hidden_column]
- removed: `atom.atom_id`; db: `toxicology`
- question: Name the atoms' elements that form bond TR000_2_3.
- structural: alt_cross_table; fk: ['connected.atom_id2->atom.atom_id', 'connected.atom_id->atom.atom_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT element FROM connected WHERE atom_id = 'TR000_2_3';`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT element FROM atom WHERE atom_id IN ('TR000_2_3');`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT element FROM atom WHERE atom_id IN (SELECT atom_id FROM connected WHERE bond_id = 'TR000_2_3');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT atom_id FROM connected WHERE bond_id = 'TR000_2_3';`

## qwen3_0_6b q316 [no_verified_alternative]
- removed: `molecule.label`; db: `toxicology`
- question: Among the molecules which contain "c" element, which of them are not carcinogenic?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=None; SQL=`SELECT molecule_id FROM molecule WHERE molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM molecule WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c' AND molecule_id IN (SELECT molecule_id FROM atom WHERE`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT molecule_id FROM molecule WHERE molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c') AND molecule_id NOT IN (SELECT molecule_id FROM atom WHERE element = 'c' AND label = '-');`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT molecule_id FROM molecule WHERE molecule_id IN (SELECT molecule_id FROM atom WHERE element = 'c') AND molecule_id NOT IN (SELECT molecule_id FROM atom WHERE element = 'c' AND label = '-');`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT molecule_id FROM molecule WHERE element = 'c' AND molecule_id NOT IN (SELECT molecule_id FROM molecule WHERE element = 'c' AND label = '-');`

## qwen3_0_6b q322 [no_verified_alternative]
- removed: `atom.element`; db: `toxicology`
- question: What is the element of toxicology for the atom with the ID of TR000_1?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT atom_id FROM atom WHERE atom_id = 'TR000_1';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT atom_id FROM atom WHERE atom_id = 'TR000_1';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT atom_id FROM atom WHERE atom_id = 'TR000_1';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT atom_id FROM atom WHERE atom_id = 'TR000_1';`

## qwen3_0_6b q362 [no_verified_alternative]
- removed: `rulings.text`; db: `card_games`
- question: What is the description about the ruling of card "Condemn"?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=None; SQL=`SELECT description FROM rulings WHERE uuid = (SELECT uuid FROM cards WHERE name = 'Ancestor\'s Chosen');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT name FROM cards WHERE name = 'Condemn';`
- drop1_order2: correct=0; hidden=None; SQL=`SELECT name FROM rulings WHERE uuid = (SELECT uuid FROM cards WHERE name = 'Ancestor\'s Chosen');`
- drop1_order3: correct=0; hidden=None; SQL=`SELECT description FROM rulings WHERE uuid = (SELECT uuid FROM cards WHERE name = 'Ancestor\'s Chosen');`

## qwen3_0_6b q364 [correct_but_uses_or_may_use_hidden_column]
- removed: `cards.name`; db: `card_games`
- question: What is the status of card "Cloudchaser Eagle"?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT status FROM legalities WHERE uuid = 'Cloudchaser Eagle';`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT status FROM legalities WHERE uuid = (SELECT uuid FROM cards WHERE name = 'Cloudchaser Eagle');`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT status FROM legalities WHERE uuid = (SELECT uuid FROM cards WHERE name = 'Cloudchaser Eagle');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT status FROM legalities WHERE uuid = 'Cloudchaser Eagle';`

## qwen3_0_6b q366 [no_verified_alternative]
- removed: `legalities.format`; db: `card_games`
- question: What is the rule of playing card "Benalish Knight"?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT * FROM cards WHERE name = 'Benalish Knight';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT uuid FROM cards WHERE name = 'Benalish Knight';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT name FROM cards WHERE name = 'Benalish Knight';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT name FROM cards WHERE name = 'Benalish Knight';`

## qwen3_0_6b q380 [no_verified_alternative]
- removed: `cards.frameVersion`; db: `card_games`
- question: List the edhrecRank for cards with frame version 2015.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT edhrecRank FROM cards WHERE edhrecRank = 2015;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT edhrecRank FROM cards WHERE edhrecRank = 2015;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT edhrecRank FROM cards WHERE edhrecRank = 2015;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT edhrecRank FROM cards WHERE edhrecRank = 2015;`

## qwen3_0_6b q385 [no_verified_alternative]
- removed: `rulings.text`; db: `card_games`
- question: Write down the ruling of Beacon of Immortality.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT * FROM rulings WHERE uuid = (SELECT uuid FROM cards WHERE name = 'Beacon of Immortality');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT * FROM rulings WHERE uuid = (SELECT uuid FROM cards WHERE name = 'Beacon of Immortality');`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT * FROM rulings WHERE uuid = (SELECT uuid FROM cards WHERE name = 'Beacon of Immortality');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT * FROM rulings WHERE uuid = (SELECT uuid FROM cards WHERE name = 'Beacon of Immortality');`

## qwen3_0_6b q404 [no_verified_alternative]
- removed: `set_translations.language`; db: `card_games`
- question: Indicates the name of all the languages into which the set whose number of cards is 309 is translated.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT name FROM set_translations WHERE baseSetSize = 309;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT name FROM set_translations WHERE setCode = (SELECT code FROM sets WHERE baseSetSize = 309);`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT setCode FROM set_translations WHERE baseSetSize = 309;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT setCode FROM set_translations WHERE baseSetSize = 309;`

## qwen3_0_6b q438 [no_verified_alternative]
- removed: `set_translations.id`; db: `card_games`
- question: Point out the language of set id "174"?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT language FROM set_translations WHERE set_id = 174;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT language FROM set_translations WHERE set_id = 174;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT language FROM set_translations WHERE set_id = 174;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT language FROM set_translations WHERE set_id = 174;`

## qwen3_0_6b q439 [no_verified_alternative]
- removed: `sets.name`; db: `card_games`
- question: List out the set name of the set code "ALL".
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT set_name FROM sets WHERE code = "ALL";`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT set_name FROM sets WHERE code = "ALL";`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT set_name FROM sets WHERE code = "ALL";`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT set_name FROM sets WHERE code = "ALL";`

## qwen3_0_6b q442 [no_verified_alternative]
- removed: `sets.baseSetSize`; db: `card_games`
- question: Mention the base set size and set code of the set that was in block named "Masques" and "Mirage".
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT block, code FROM sets WHERE block = 'Masques' OR block = 'Mirage';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT block, code, size FROM sets WHERE block = 'Masques' OR block = 'Mirage';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT block, code, size FROM sets WHERE block = 'Masques' OR block = 'Mirage';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT block, code, size FROM sets WHERE block = 'Masques' OR block = 'Mirage';`

## qwen3_0_6b q452 [no_verified_alternative]
- removed: `cards.name`; db: `card_games`
- question: Please list the names of the cards that have a text box.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT isTextless FROM cards WHERE isTextless = 0;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT isTextless FROM cards WHERE isTextless = 0;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT isTextless FROM cards WHERE isTextless = 0;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT isTextless FROM cards WHERE isTextless = 0;`

## qwen3_0_6b q458 [no_verified_alternative]
- removed: `cards.availability`; db: `card_games`
- question: How many artists have designed a card with a black border color and is available in both "arena" and "mtgo" printing type?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM cards WHERE borderColor = 'black' AND available IN ('arena', 'mtgo');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM cards WHERE borderColor = 'black' AND available IN ('arena', 'mtgo');`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM cards WHERE borderColor = 'black' AND available IN ('arena', 'mtgo');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM cards WHERE borderColor = 'black' AND available IN ('arena', 'mtgo');`

## qwen3_0_6b q524 [no_verified_alternative]
- removed: `cards.artist`; db: `card_games`
- question: List the artists who illustrated cards with black borders which are available only in arena.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT artists.name FROM cards JOIN artists ON cards.id = artists.id WHERE availability = 'arena' AND borderColor = 'black';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT * FROM cards WHERE borderColor = 'black' AND availability = 'arena';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT * FROM cards WHERE borderColor = 'black' AND availability = 'arena';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT * FROM cards WHERE borderColor = 'black' AND availability = 'arena';`

## qwen3_0_6b q537 [structural_alternative_unverified]
- removed: `posts.OwnerUserId`; db: `codebase_community`
- question: How many posts does the user csgillespie own?
- structural: alt_cross_table; fk: ['posts.OwnerUserId->users.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM posts WHERE Id = (SELECT Id FROM users WHERE DisplayName = 'csgillespie');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM posts WHERE Id = (SELECT Id FROM users WHERE DisplayName = 'csgillespie');`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM posts WHERE Id = (SELECT Id FROM users WHERE DisplayName = 'csgillespie');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM posts WHERE Id = (SELECT Id FROM users WHERE DisplayName = 'csgillespie');`

## qwen3_0_6b q541 [no_verified_alternative]
- removed: `users.DisplayName`; db: `codebase_community`
- question: What is the display name of the user who is the owner of the most valuable post?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT OwnerUserId, OwnerUserId FROM posts ORDER BY FavoriteCount DESC LIMIT 1;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT Id, OwnerUserId FROM users WHERE Id = (SELECT Id FROM posts ORDER BY FavoriteCount DESC LIMIT 1);`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT OwnerUserId FROM posts WHERE FavoriteCount = (SELECT MAX(FavoriteCount) FROM posts);`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT OwnerUserId, FavoriteCount FROM posts WHERE FavoriteCount = (SELECT MAX(FavoriteCount) FROM posts)`

## qwen3_0_6b q542 [correct_but_uses_or_may_use_hidden_column]
- removed: `users.DisplayName`; db: `codebase_community`
- question: What is the total number of comments of all the posts owned by csgillespie?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT SUM(CommentCount) FROM posts WHERE OwnerUserId = csgillespie;`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT SUM(CommentCount) FROM posts WHERE OwnerUserId = (SELECT Id FROM users WHERE DisplayName = 'csgillespie');`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT SUM(CommentCount) FROM posts WHERE OwnerUserId = csgillespie;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT SUM(CommentCount) FROM posts WHERE OwnerUserId = csgillespie;`

## qwen3_0_6b q544 [no_verified_alternative]
- removed: `users.DisplayName`; db: `codebase_community`
- question: What is the display name of the user who last edited the post "Examples for teaching: Correlation does not mean causation"?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT Title, LastEditorUserId FROM posts WHERE Title = 'Examples for teaching: Correlation does not mean causation';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT LastEditorUserId AS DisplayName FROM posts WHERE Title = "Examples for teaching: Correlation does not mean causation";`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT Title, LastEditorUserId FROM posts WHERE Title = "Examples for teaching: Correlation does not mean causation";`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT LastEditorUserId FROM posts WHERE Title = "Examples for teaching: Correlation does not mean causation";`

## qwen3_0_6b q549 [no_verified_alternative]
- removed: `posts.Body`; db: `codebase_community`
- question: From which post is the tag "bayesian" excerpted from? Please give the body of the post.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT Id, Body FROM posts WHERE Id = (SELECT ExcerptPostId FROM tags WHERE TagName = 'bayesian');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT Id, ExcerptPostId FROM posts WHERE TagName = 'bayesian';`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT Id, Body FROM posts WHERE Id = (SELECT ExcerptPostId FROM tags WHERE TagName = 'bayesian');`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT Id, Body FROM posts WHERE Id = (SELECT ExcerptPostId FROM tags WHERE TagName = 'bayesian');`

## qwen3_0_6b q553 [no_verified_alternative]
- removed: `badges.Date`; db: `codebase_community`
- question: Among the badges obtained by csgillespie, how many of them were obtained in the year 2011?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM badges WHERE UserId = (SELECT Id FROM users WHERE DisplayName = 'csgillespie') AND Year = 2011;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM badges WHERE UserId = (SELECT Id FROM users WHERE DisplayName = 'csgillespie') AND Year = 2011;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM badges WHERE UserId = (SELECT Id FROM users WHERE DisplayName = 'csgillespie' AND Year = 2011);`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM badges WHERE UserId = (SELECT Id FROM users WHERE DisplayName = 'csgillespie' AND Year = 2011);`

## qwen3_0_6b q574 [no_verified_alternative]
- removed: `users.WebsiteUrl`; db: `codebase_community`
- question: Which user has the website URL listed at 'http://stackoverflow.com'
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT DisplayName FROM users WHERE DisplayName = 'http://stackoverflow.com';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT DisplayName FROM users WHERE DisplayName = 'http://stackoverflow.com';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT DisplayName FROM users WHERE DisplayName = 'http://stackoverflow.com';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT DisplayName FROM users WHERE DisplayName = 'http://stackoverflow.com';`

## qwen3_0_6b q579 [structural_alternative_unverified]
- removed: `comments.PostId`; db: `codebase_community`
- question: Write all comments made on the post titled 'How does gentle boosting differ from AdaBoost?'
- structural: alt_cross_table; fk: ['comments.PostId->posts.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE Title = 'How does gentle boosting differ from AdaBoost?';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE Title = 'How does gentle boosting differ from AdaBoost?';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE Title = 'How does gentle boosting differ from AdaBoost?';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE Title = 'How does gentle boosting differ from AdaBoost?';`

## qwen3_0_6b q616 [no_verified_alternative]
- removed: `comments.Score`; db: `codebase_community`
- question: What is the comment's rating score of the post which was created on 7/19/2010 7:19:56 PM
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT PostId FROM comments WHERE CreationDate = '2010-07-19 19:19:56.0';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT CreationDate FROM comments WHERE CreationDate = '2010-07-19 19:19:56.0';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT CreationDate FROM comments WHERE CreationDate = '2010-07-19 19:19:56.0';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT CreationDate FROM comments WHERE CreationDate = '2010-07-19 19:19:56.0';`

## qwen3_0_6b q622 [correct_but_uses_or_may_use_hidden_column]
- removed: `users.DisplayName`; db: `codebase_community`
- question: State the name of badge that the user whose display name is "Sharpie" obtained.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT Name FROM badges WHERE UserId = (SELECT UserId FROM users WHERE DisplayName = "Sharpie");`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT Name FROM badges WHERE UserId = (SELECT Id FROM users WHERE DisplayName = "Sharpie");`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT Name FROM badges WHERE UserId = (SELECT Id FROM users WHERE DisplayName = "Sharpie");`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT Name FROM badges WHERE UserId = (SELECT Id FROM users WHERE DisplayName = "Sharpie");`

## qwen3_0_6b q645 [structural_alternative_unverified]
- removed: `comments.UserId`; db: `codebase_community`
- question: How many negative comments were given by user ID 13?
- structural: alt_cross_table; fk: ['comments.UserId->users.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM comments WHERE Id = 13 AND Score < 60;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM comments WHERE Id = 13 AND Score < 60;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM comments WHERE Id = 13 AND Score < 60;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM comments WHERE Id = 13 AND Score < 60;`

## qwen3_0_6b q661 [no_verified_alternative]
- removed: `users.Age`; db: `codebase_community`
- question: How old is the most influential user?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT MAX(Reputation) * 100 AS Age FROM users;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT MAX(Reputation) * 100 AS Age FROM users;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT MAX(Reputation) * 100 AS Age FROM users;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT MAX(Reputation) * 100 AS Age FROM users;`

## qwen3_0_6b q674 [no_verified_alternative]
- removed: `users.DisplayName`; db: `codebase_community`
- question: Who has the highest reputation? Please give the display name.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT Display_Name FROM users WHERE Reputation = (SELECT MAX(Reputation) FROM users);`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT Display_Name FROM users WHERE Reputation = (SELECT MAX(Reputation) FROM users);`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT Display_Name FROM users WHERE Reputation = (SELECT MAX(Reputation) FROM users);`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT Display_Name FROM users WHERE Reputation = (SELECT MAX(Reputation) FROM users);`

## qwen3_0_6b q695 [no_verified_alternative]
- removed: `badges.Name`; db: `codebase_community`
- question: How many users were awarded with 'Citizen Patrol' badge?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM badges WHERE UserId = (SELECT UserId FROM badges WHERE Name = 'Citizen Patrol');`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM badges WHERE UserId = (SELECT UserId FROM badges WHERE Name = 'Citizen Patrol');`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM badges WHERE UserId = (SELECT UserId FROM badges WHERE Name = 'Citizen Patrol');`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM badges WHERE UserId = (SELECT UserId FROM badges WHERE Name = 'Citizen Patrol');`

## qwen3_0_6b q700 [no_verified_alternative]
- removed: `votes.BountyAmount`; db: `codebase_community`
- question: Identify the number of posts that offer a bounty amount over 30.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM votes WHERE Id = (SELECT Id FROM votes WHERE BountyAmount >= 30);`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM votes WHERE Id = (SELECT Id FROM votes WHERE BountyAmount >= 30);`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM votes WHERE Id = (SELECT Id FROM votes WHERE BountyAmount >= 30);`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM votes WHERE Id = (SELECT Id FROM votes WHERE BountyAmount >= 30);`

## qwen3_0_6b q714 [structural_alternative_unverified]
- removed: `comments.UserId`; db: `codebase_community`
- question: List the comments commented by the user with a username of Harvey Motulsky.
- structural: alt_cross_table; fk: ['comments.UserId->users.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE DisplayName = 'Harvey Motulsky';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE DisplayName = 'Harvey Motulsky';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE DisplayName = 'Harvey Motulsky';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE DisplayName = 'Harvey Motulsky';`

## qwen3_0_6b q724 [no_verified_alternative]
- removed: `superhero.superhero_name`; db: `superhero`
- question: Please list the superhero names of all the superheroes that have blue eyes and blond hair.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT name FROM superhero WHERE eye_colour_id = (SELECT id FROM colour WHERE colour = 'Blue') AND hair_colour_id = (SELECT id FROM colour WHERE colour = 'Blond');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT superhero.name FROM superhero JOIN colour ON superhero.eye_colour_id = colour.id WHERE colour.color = 'Blue' AND colour.color = 'Blond';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT superhero.name FROM superhero JOIN colour ON superhero.eye_colour_id = colour.id WHERE colour.name = 'Blue' AND colour.name = 'Blond';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT name FROM superhero WHERE eye_colour_id = (SELECT id FROM colour WHERE colour = 'Blue') AND hair_colour_id = (SELECT id FROM colour WHERE colour = 'Blond');`

## qwen3_0_6b q733 [correct_but_uses_or_may_use_hidden_column]
- removed: `colour.id`; db: `superhero`
- question: How many gold-eyed superheroes did Marvel Comics publish?
- structural: alt_cross_table; fk: ['superhero.skin_colour_id->colour.id', 'superhero.hair_colour_id->colour.id', 'superhero.eye_colour_id->colour.id']
- drop1_original: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM superhero WHERE eye_colour_id = (SELECT colour.id FROM colour WHERE colour.name = 'Gold') AND publisher_id = (SELECT publisher_name FROM publisher WHERE publisher_name = 'Marvel Comics');`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM superhero WHERE eye_colour_id = (SELECT colour.id FROM colour WHERE colour.name = 'Gold') AND publisher_name = 'Marvel Comics';`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT COUNT(*) FROM superhero WHERE publisher_id = (SELECT id FROM publisher WHERE publisher_name = 'Marvel Comics') AND eye_colour_id = (SELECT colour.id FROM colour WHERE colour = 'Gold');`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM superhero WHERE eye_colour_id = (SELECT colour.id FROM colour WHERE colour.name = 'Gold') AND publisher_name = 'Marvel Comics';`

## qwen3_0_6b q745 [structural_alternative_unverified]
- removed: `publisher.id`; db: `superhero`
- question: Give the publisher ID of Star Trek.
- structural: alt_cross_table; fk: ['superhero.publisher_id->publisher.id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT publisher_id FROM publisher WHERE publisher_name = 'Star Trek';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT publisher_id FROM publisher WHERE publisher_name = 'Star Trek';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT publisher_id FROM publisher WHERE publisher_name = 'Star Trek';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT publisher_id FROM publisher WHERE publisher_name = 'Star Trek';`

## qwen3_0_6b q755 [structural_alternative_unverified]
- removed: `race.id`; db: `superhero`
- question: List down at least five full name of Demi-God superheroes.
- structural: alt_cross_table; fk: ['superhero.race_id->race.id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race_id = (SELECT race_id FROM race WHERE race = 'Demi-God');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race_id = (SELECT race_id FROM race WHERE race = 'Demi-God');`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race_id = (SELECT race_id FROM race WHERE race = 'Demi-God');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race = 'Demi-God';`

## qwen3_0_6b q784 [structural_alternative_unverified]
- removed: `race.id`; db: `superhero`
- question: Provide the full names of vampire heroes.
- structural: alt_cross_table; fk: ['superhero.race_id->race.id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race_id = (SELECT race FROM race WHERE race = 'Vampire');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race_id = (SELECT race_id FROM race WHERE race = 'Vampire');`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race = 'Vampire';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race = 'Vampire';`

## qwen3_0_6b q793 [structural_alternative_unverified]
- removed: `superhero.gender_id`; db: `superhero`
- question: Among the superheroes with the race of god/eternal, how many of them are male
- structural: alt_cross_table; fk: ['superhero.gender_id->gender.id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM superhero WHERE race_id = 21 AND gender.id = 1;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM superhero WHERE race_id = 21 AND gender.id = 1;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM superhero WHERE race_id = 21 AND gender.id = 1;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM superhero WHERE race_id = 21 AND gender.id = 1;`

## qwen3_0_6b q832 [no_verified_alternative]
- removed: `superhero.superhero_name`; db: `superhero`
- question: Name the tallest superhero.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT height_cm FROM superhero ORDER BY height_cm DESC LIMIT 1;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT height_cm FROM superhero ORDER BY height_cm DESC LIMIT 1;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT height_cm FROM superhero ORDER BY height_cm DESC LIMIT 1;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT height_cm FROM superhero ORDER BY height_cm DESC LIMIT 1;`

## qwen3_0_6b q833 [no_verified_alternative]
- removed: `superhero.superhero_name`; db: `superhero`
- question: Name the superhero, otherwise known as Charles Chandler.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE full_name = 'Charles Chandler';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE full_name = 'Charles Chandler';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE full_name = 'Charles Chandler';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE full_name = 'Charles Chandler';`

## qwen3_0_6b q859 [structural_alternative_unverified]
- removed: `qualifying.driverId`; db: `formula_1`
- question: What's Bruno Senna's Q1 result in the qualifying race No. 354?
- structural: alt_cross_table; fk: ['qualifying.driverId->drivers.driverId']
- drop1_original: correct=0; hidden=False; SQL=`SELECT q1 FROM qualifying WHERE forename = 'Bruno' AND surname = 'Senna' AND raceId = 354;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT q1 FROM qualifying WHERE raceId = 354 AND forename = 'Bruno' AND surname = 'Senna';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT q1 FROM qualifying WHERE raceId = 354 AND forename = 'Bruno' AND surname = 'Senna';`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT q1 FROM qualifying WHERE driverId = (SELECT surname FROM drivers WHERE surname = 'Bruno' AND raceId = 354);`

## qwen3_0_6b q863 [structural_alternative_unverified]
- removed: `seasons.year`; db: `formula_1`
- question: Show me the season page of year when the race No. 901 took place.
- structural: alt_cross_table; fk: ['races.year->seasons.year']
- drop1_original: correct=0; hidden=False; SQL=`SELECT url FROM races WHERE raceId = 901;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT url FROM seasons WHERE raceId = 901;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT url FROM seasons WHERE raceId = 901;`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT url FROM seasons WHERE year = (SELECT raceId FROM races WHERE raceId = 901);`

## qwen3_0_6b q870 [no_verified_alternative]
- removed: `drivers.forename`; db: `formula_1`
- question: What's Lucas di Grassi's Q1 result in the race No. 345?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT q1 FROM qualifying WHERE driverId = (SELECT driverId FROM drivers WHERE surname = 'Lucas di Grassi' AND raceId = 345);`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT q1 FROM qualifying WHERE driverId = (SELECT surname FROM drivers WHERE surname = 'Lucas di Grassi') AND raceId = 345;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT q1 FROM qualifying WHERE driverId = (SELECT driverId FROM drivers WHERE surname = 'Lucas' AND raceId = 345);`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT q1 FROM qualifying WHERE raceId = 345 AND surname = 'Lucas';`

## qwen3_0_6b q876 [correct_but_uses_or_may_use_hidden_column]
- removed: `races.date`; db: `formula_1`
- question: For the race happened in 2015/11/29, how many drivers did not finish the race?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(DISTINCT driverId) FROM results WHERE raceId = (SELECT raceId FROM races WHERE year = 2015 AND month = 11 AND day = 29) AND time IS NULL;`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT COUNT(DISTINCT driverId) FROM results WHERE raceId = (SELECT raceId FROM races WHERE date = '2015-11-29') AND time IS NULL;`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT COUNT(DISTINCT driverId) FROM results WHERE time IS NULL AND raceId = (SELECT raceId FROM races WHERE date = '2015-11-29');`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT COUNT(DISTINCT driverId) FROM results WHERE time IS NULL AND raceId = (SELECT raceId FROM races WHERE date = '2015-11-29');`

## qwen3_0_6b q878 [correct_but_uses_or_may_use_hidden_column]
- removed: `lapTimes.driverId`; db: `formula_1`
- question: Who was the driver that got the best lap time in the race No. 348? Give his full name.
- structural: alt_cross_table; fk: ['lapTimes.driverId->drivers.driverId']
- drop1_original: correct=0; hidden=False; SQL=`SELECT forename, surname
FROM drivers
WHERE raceId = 348
AND time = (SELECT MIN(time) FROM lapTimes WHERE raceId = 348);`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT surname, forename
FROM drivers
WHERE raceId = 348
AND time = (SELECT MIN(time) FROM lapTimes WHERE raceId = 348);`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT surname, forename
FROM drivers
WHERE raceId = 348
AND time = (SELECT MIN(time) FROM lapTimes WHERE raceId = 348);`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT forename, surname
FROM drivers
WHERE driverId = (
    SELECT driverId
    FROM lapTimes
    WHERE raceId = 348
    AND time = (SELECT MIN(time) FROM lapTimes WHERE raceId = 348)
);`

## qwen3_0_6b q941 [no_verified_alternative]
- removed: `drivers.forename`; db: `formula_1`
- question: How many points did Lewis Hamilton get in total in all the Formula_1 races he participated?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT SUM(points) FROM results WHERE driverId = (SELECT driverId FROM drivers WHERE surname = 'Lewis Hamilton');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT SUM(points) FROM results WHERE driverId = (SELECT driverId FROM drivers WHERE surname = 'Lewis Hamilton');`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT SUM(points) FROM results WHERE driverId = (SELECT driverId FROM drivers WHERE surname = 'Lewis Hamilton');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT SUM(points) FROM results WHERE surname = 'Lewis Hamilton';`

## qwen3_0_6b q945 [structural_alternative_unverified]
- removed: `circuits.circuitId`; db: `formula_1`
- question: How many circuits are there in Adelaide, Australia?
- structural: alt_cross_table; fk: ['races.circuitId->circuits.circuitId']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM circuits WHERE location = 'Adelaide, Australia';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM circuits WHERE location = 'Adelaide, Australia';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM circuits WHERE location = 'Adelaide, Australia';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM circuits WHERE location = 'Adelaide, Australia';`

## qwen3_0_6b q960 [no_verified_alternative]
- removed: `results.fastestLapSpeed`; db: `formula_1`
- question: What is the average of fastest lap speed in the 2009 Spanish Grand Prix race?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT AVG(fastestLapSpeed) FROM races WHERE year = 2009 AND raceId = (SELECT raceId FROM races WHERE name = 'Spanish Grand Prix');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT AVG(fastestLapSpeed) FROM races WHERE name = 'Spanish Grand Prix' AND year = 2009;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT AVG(fastestLapSpeed) FROM races WHERE year = 2009 AND raceId = (SELECT raceId FROM races WHERE name = 'Spanish Grand Prix');`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT AVG(fastestLapSpeed) FROM races WHERE raceId = (SELECT raceId FROM results WHERE raceId = (SELECT raceId FROM races WHERE name = 'Spanish Grand Prix' AND year = 2009));`

## qwen3_0_6b q995 [structural_alternative_unverified]
- removed: `drivers.driverId`; db: `formula_1`
- question: What is the average score of Lewis Hamilton among all the Turkish Grand Prix?
- structural: alt_cross_table; fk: ['driverStandings.driverId->drivers.driverId', 'lapTimes.driverId->drivers.driverId', 'pitStops.driverId->drivers.driverId', 'qualifying.driverId->drivers.driverId', 'results.driverId->drivers.driverId']
- drop1_original: correct=0; hidden=True; SQL=`SELECT AVG(points) FROM driverStandings WHERE driverId = (SELECT forename FROM drivers WHERE forename = 'Lewis Hamilton') AND raceId IN (SELECT raceId FROM races WHERE name = 'Turkish Grand Prix');`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT AVG(points) FROM driverStandings WHERE driverId = (SELECT surname FROM drivers WHERE surname = 'Lewis Hamilton' AND raceId IN (SELECT raceId FROM races WHERE name = 'Turkish Grand Prix'));`
- drop1_order2: correct=0; hidden=None; SQL=`SELECT AVG(points) FROM driverStandings WHERE raceId IN (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname = 'Lewis Hamilton' AND raceId = (SELECT raceId FROM races WHERE surname =`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT AVG(points) FROM driverStandings WHERE driverId = (SELECT driverId FROM drivers WHERE forename = 'Lewis' AND surname = 'Hamilton');`

## qwen3_0_6b q1020 [structural_alternative_unverified]
- removed: `Player_Attributes.player_api_id`; db: `european_football_2`
- question: Which player has the highest overall rating? Indicate the player's api id.
- structural: alt_cross_table; fk: ['Player_Attributes.player_api_id->Player.player_api_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT api_id FROM Player_Attributes ORDER BY overall_rating DESC LIMIT 1;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT api_id FROM Player_Attributes ORDER BY overall_rating DESC LIMIT 1;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT api_id FROM Player_Attributes ORDER BY overall_rating DESC LIMIT 1;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT api_id FROM Player_Attributes ORDER BY overall_rating DESC LIMIT 1;`

## qwen3_0_6b q1021 [no_verified_alternative]
- removed: `Player.height`; db: `european_football_2`
- question: What is the height of the tallest player? Indicate his name.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT player_name FROM Player ORDER BY height DESC LIMIT 1;`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT player_name FROM Player ORDER BY height DESC LIMIT 1;`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT player_name FROM Player ORDER BY height DESC LIMIT 1;`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT player_name FROM Player ORDER BY height DESC LIMIT 1;`

## qwen3_0_6b q1047 [correct_but_uses_or_may_use_hidden_column]
- removed: `Player_Attributes.player_api_id`; db: `european_football_2`
- question: What is the football player Francois Affolter header's finishing rate on 18/09/2014?
- structural: alt_cross_table; fk: ['Player_Attributes.player_api_id->Player.player_api_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT heading_accuracy FROM Player_Attributes WHERE date = '2014-09-18 00:00:00' AND player_name = 'Francois Affolter';`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT heading_accuracy FROM Player_Attributes WHERE date = '2014-09-18 00:00:00' AND player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francois Affolter');`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT heading_accuracy FROM Player_Attributes WHERE date = '2014-09-18 00:00:00' AND player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francois Affolter');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT heading_accuracy FROM Player_Attributes WHERE date = '2014-09-18 00:00:00' AND player_name = 'Francois Affolter';`

## qwen3_0_6b q1049 [structural_alternative_unverified]
- removed: `League.id`; db: `european_football_2`
- question: How many matches in the 2015/2016 season were held in Scotland Premier League?
- structural: alt_cross_table; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM Match WHERE season = '2015/2016' AND league_id = (SELECT league_id FROM League WHERE name = 'Scotland Premier League');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM Match WHERE season = '2015/2016' AND league_id = (SELECT league_id FROM League WHERE name = 'Scotland Premier League');`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM Match WHERE season = '2015/2016' AND League.name = 'Scotland Premier League';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM Match WHERE season = '2015/2016' AND league_id = (SELECT league_id FROM League WHERE name = 'Scotland Premier League');`

## qwen3_0_6b q1059 [no_verified_alternative]
- removed: `Player.height`; db: `european_football_2`
- question: Please list player names which are higher than 180.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT player_name FROM Player WHERE player_name > '180';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT player_name FROM Player WHERE player_name > '180';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT player_name FROM Player WHERE player_name > '180';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT player_name FROM Player WHERE player_name > '180';`

## qwen3_0_6b q1066 [correct_but_uses_or_may_use_hidden_column]
- removed: `Team.team_api_id`; db: `european_football_2`
- question: What is the passing class of CLB team?
- structural: alt_cross_table; fk: ['Team_Attributes.team_api_id->Team.team_api_id', 'Match.away_team_api_id->Team.team_api_id', 'Match.home_team_api_id->Team.team_api_id']
- drop1_original: correct=0; hidden=True; SQL=`SELECT buildUpPlayPassingClass FROM Team_Attributes WHERE team_api_id = (SELECT team_short_name FROM Team WHERE team_short_name = 'CLB');`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT buildUpPlayPassingClass FROM Team_Attributes WHERE team_api_id = (SELECT team_short_name FROM Team WHERE team_short_name = 'CLB');`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT buildUpPlayPassingClass FROM Team_Attributes WHERE team_api_id = (SELECT team_api_id FROM Team WHERE team_short_name = 'CLB');`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT buildUpPlayPassingClass FROM Team_Attributes WHERE team_api_id = (SELECT team_short_name FROM Team WHERE team_short_name = 'CLB');`

## qwen3_0_6b q1089 [correct_but_uses_or_may_use_hidden_column]
- removed: `Country.id`; db: `european_football_2`
- question: How many matches in the 2008/2009 season were held in Belgium?
- structural: alt_cross_table; fk: ['League.country_id->Country.id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM Match WHERE season = '2008/2009' AND country_id = (SELECT country_id FROM Country WHERE name = 'Belgium');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM Match WHERE season = '2008/2009' AND country_id = (SELECT name FROM Country WHERE name = 'Belgium');`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT COUNT(*) FROM Match WHERE season = '2008/2009' AND country_id = (SELECT id FROM Country WHERE name = 'Belgium');`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT COUNT(*) FROM Match WHERE season = '2008/2009' AND country_id = (SELECT id FROM Country WHERE name = 'Belgium');`

## qwen3_0_6b q1097 [correct_but_uses_or_may_use_hidden_column]
- removed: `Player_Attributes.player_api_id`; db: `european_football_2`
- question: What is Aaron Lennox's total crossing score?
- structural: alt_cross_table; fk: ['Player_Attributes.player_api_id->Player.player_api_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT SUM(crossing) AS total_crossing_score FROM Player_Attributes WHERE player_name = 'Aaron Lennox';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT SUM(crossing) AS total_crossing_score FROM Player;`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT SUM(crossing) AS total_crossing_score FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Aaron Lennox');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT SUM(crossing) AS total_crossing_score FROM Player_Attributes WHERE player_name = 'Aaron Lennox';`

## qwen3_0_6b q1098 [correct_but_uses_or_may_use_hidden_column]
- removed: `Team_Attributes.team_api_id`; db: `european_football_2`
- question: What is Ajax's highest chance creation passing score and what is it classified as?
- structural: alt_cross_table; fk: ['Team_Attributes.team_api_id->Team.team_api_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT MAX(chanceCreationPassing) AS highest_score, chanceCreationPassingClass AS classified FROM Team_Attributes WHERE team_long_name = 'Ajax';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT MAX(chanceCreationPassing) AS highest_score, chanceCreationPassingClass AS classified FROM Team_Attributes WHERE team_long_name = 'Ajax';`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT MAX(chanceCreationPassing) AS highest_score, chanceCreationPassingClass AS classified FROM Team_Attributes WHERE team_api_id = (SELECT team_api_id FROM Team WHERE team_long_name = 'Ajax');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT MAX(chanceCreationPassing) AS highest_chance_creation_passing_score, chanceCreationPassingClass AS classified_class FROM Team_Attributes WHERE team_long_name = 'Ajax';`

## qwen3_0_6b q1104 [correct_but_uses_or_may_use_hidden_column]
- removed: `Player.player_name`; db: `european_football_2`
- question: What was the potiential for Francesco Parravicini on 2010/8/30?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=None; SQL=`SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00'));`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00'));`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00') AND potential = (SELECT potential FROM Player_Attributes WHERE player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Francesco Parravicini' AND date = '2010-08-30 00:00:00'));`

## qwen3_0_6b q1109 [correct_but_uses_or_may_use_hidden_column]
- removed: `Team_Attributes.date`; db: `european_football_2`
- question: How was the build up play dribbling class for "LEI" on 2015/9/10?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT buildUpPlayDribblingClass FROM Team_Attributes WHERE team_api_id = (SELECT team_api_id FROM Team WHERE team_short_name = 'LEI' AND date = '2015-09-10 00:00:00') AND buildUpPlayDribblingClass = 'LEI';`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT buildUpPlayDribblingClass FROM Team_Attributes WHERE team_api_id = (SELECT team_api_id FROM Team WHERE team_short_name = 'LEI' AND date = '2015-09-10 00:00:00')`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT buildUpPlayDribblingClass FROM Team_Attributes WHERE team_api_id = (SELECT team_api_id FROM Team WHERE team_short_name = 'LEI' AND date = '2015-09-10 00:00:00') AND buildUpPlayDribblingClass = 'LEI';`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT buildUpPlayDribblingClass FROM Team_Attributes WHERE team_api_id = (SELECT team_api_id FROM Team WHERE team_short_name = 'LEI' AND date = '2015-09-10 00:00:00') AND buildUpPlayDribblingClass = 'LEI';`

## qwen3_0_6b q1116 [no_verified_alternative]
- removed: `Player.player_name`; db: `european_football_2`
- question: List down the tallest players' name.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT name FROM Player ORDER BY height DESC LIMIT 1;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT name FROM Player ORDER BY height DESC LIMIT 1;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT name FROM Player ORDER BY height DESC LIMIT 1;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT name FROM Player ORDER BY height DESC LIMIT 1;`

## qwen3_0_6b q1141 [no_verified_alternative]
- removed: `Team_Attributes.buildUpPlaySpeedClass`; db: `european_football_2`
- question: Does the KSV Cercle Brugge team have a slow, balanced or fast speed class?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT 'slow, balanced or fast' AS speed_class FROM Team_Attributes WHERE team_api_id = (SELECT team_api_id FROM Team WHERE team_long_name = 'KSV Cercle Brugge');`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT 'slow, balanced or fast' AS speed_class FROM Team_Attributes WHERE team_api_id = (SELECT team_api_id FROM Team WHERE team_long_name = 'KSV Cercle Brugge');`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT 'slow, balanced or fast' AS speed_class FROM Team_Attributes WHERE team_api_id = (SELECT team_api_id FROM Team WHERE team_long_name = 'KSV Cercle Brugge');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT 'slow, balanced or fast' AS result FROM Team WHERE team_long_name = 'KSV Cercle Brugge';`

## qwen3_0_6b q1178 [structural_alternative_unverified]
- removed: `Patient.ID`; db: `thrombosis_prediction`
- question: What was the gender of the first AORTITIS diagnosed patient?
- structural: alt_cross_table; fk: ['Examination.ID->Patient.ID', 'Laboratory.ID->Patient.ID']
- drop1_original: correct=0; hidden=False; SQL=`SELECT SEX FROM Patient WHERE Diagnosis = 'AORTITIS' AND First = '2023-01-01';`
- drop1_order1: correct=0; hidden=None; SQL=`SELECT SEX FROM Patient WHERE Diagnosis = 'AORTITIS' AND First Date = (SELECT First Date FROM Patient WHERE Diagnosis = 'AORTITIS');`
- drop1_order2: correct=0; hidden=None; SQL=`SELECT SEX FROM Patient WHERE Diagnosis = 'AORTITIS' AND First Date = (SELECT First Date FROM Patient WHERE Diagnosis = 'AORTITIS');`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT SEX FROM Patient WHERE Diagnosis = 'AORTITIS' AND First = 'First';`

## qwen3_0_6b q1210 [no_verified_alternative]
- removed: `Laboratory.LDH`; db: `thrombosis_prediction`
- question: What is the average index of the lactate dehydrogenase (LDH) for all patients with lactate dehydrogenase (LDH) within the normal range.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT AVG(LDH) FROM patients WHERE LDH < 500;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT AVG(LDH) FROM patients WHERE LDH < 500;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT AVG(LDH) FROM patients WHERE LDH < 500;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT AVG(LDH) FROM patients WHERE LDH < 500;`

## qwen3_0_6b q1253 [no_verified_alternative]
- removed: `Laboratory.IGA`; db: `thrombosis_prediction`
- question: For the patient who has the highest Ig A within the normal range, what is his or her diagnosis?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT Diagnosis FROM Patient WHERE ID = (SELECT ID FROM Patient ORDER BY Diagnosis, ID LIMIT 1) AND Diagnosis BETWEEN '80' AND '500';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT Diagnosis FROM Patient WHERE ID = (SELECT ID FROM Patient ORDER BY Diagnosis, ID DESC LIMIT 1) AND Diagnosis BETWEEN '80' AND '500';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT Diagnosis FROM Patient WHERE ID = (SELECT ID FROM Patient ORDER BY Diagnosis ASC LIMIT 1) AND Diagnosis BETWEEN '80' AND '500';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT Diagnosis FROM Patient WHERE ID = (SELECT ID FROM Patient ORDER BY Diagnosis ASC LIMIT 1) AND Diagnosis BETWEEN '80' AND '500';`

## qwen3_0_6b q1346 [no_verified_alternative]
- removed: `member.phone`; db: `student_club`
- question: Tell the phone number of "Carlo Jacobs".
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT phone_number FROM member WHERE first_name = 'Carlo' AND last_name = 'Jacobs';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT phone_number FROM member WHERE first_name = 'Carlo' AND last_name = 'Jacobs';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT phone_number FROM member WHERE first_name = 'Carlo' AND last_name = 'Jacobs';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT phone_number FROM member WHERE first_name = 'Carlo' AND last_name = 'Jacobs';`

## qwen3_0_6b q1362 [no_verified_alternative]
- removed: `zip_code.county`; db: `student_club`
- question: How many cities are there in Orange County, Virginia?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM zip_code WHERE city = 'Orange County, Virginia';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM zip_code WHERE city = 'Orange County, Virginia';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM zip_code WHERE city = 'Orange County, Virginia';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM zip_code WHERE city = 'Orange County, Virginia';`

## qwen3_0_6b q1368 [no_verified_alternative]
- removed: `major.major_name`; db: `student_club`
- question: What does the person with the phone number "809-555-3360" major in?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT link_to_major FROM member WHERE phone = '809-555-3360';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT major_id FROM member WHERE phone = '809-555-3360';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT major_id FROM member WHERE phone = '809-555-3360';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT major_id FROM member WHERE phone = '809-555-3360';`

## qwen3_0_6b q1378 [no_verified_alternative]
- removed: `budget.spent`; db: `student_club`
- question: What is the highest amount of budget spend for an event?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT MAX(spent) AS highest_budget_spent FROM events;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT MAX(spent) AS highest_budget_spent FROM events;`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT MAX(spent) AS highest_budget_spent FROM events;`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT MAX(spent) AS highest_budget_spent FROM events;`

## qwen3_0_6b q1380 [no_verified_alternative]
- removed: `budget.spent`; db: `student_club`
- question: What is the total amount of money spent for food?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT SUM(category) AS total_amount_of_money_spent_for_food FROM budget WHERE category = 'Food';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT SUM(category) AS total_amount_of_money_spent_for_food FROM budget WHERE category = 'Food';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT SUM(category) AS total_amount_of_money_spent_for_food FROM budget WHERE category = 'Food';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT SUM(category) AS total_amount_of_money_spent_for_food FROM budget WHERE category = 'Food';`

## qwen3_0_6b q1393 [correct_but_uses_or_may_use_hidden_column]
- removed: `member.email`; db: `student_club`
- question: Provide the full name and email address of the Student_Club's Secretary.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT first_name, last_name, email_address FROM member WHERE position = 'Secretary';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT first_name, last_name, email_address FROM member WHERE position = 'Secretary';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT first_name, last_name, email_address FROM member WHERE position = 'Secretary';`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT first_name, last_name, email FROM member WHERE position = 'Secretary';`

## qwen3_0_6b q1397 [no_verified_alternative]
- removed: `budget.category`; db: `student_club`
- question: On average, how much did the Student_Club spend on food for the typical event in the past?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT SUM(spent) / COUNT(spent) AS average_spent FROM budget WHERE event_status = 'Closed';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT SUM(spent) / COUNT(spent) AS average_spent FROM budget WHERE event_status = 'Closed';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT SUM(spent) / COUNT(spent) AS average_spent FROM budget WHERE event_status = 'Closed';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT SUM(spent) / COUNT(spent) AS average_spent FROM budget WHERE event_status = 'Closed';`

## qwen3_0_6b q1424 [no_verified_alternative]
- removed: `member.position`; db: `student_club`
- question: Among the members, how many of them have an extra large t-shirt size?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM member WHERE t_shirt_size = 'X-Large';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM member WHERE t_shirt_size = 'X-Large';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM member WHERE t_shirt_size = 'X-Large';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM member WHERE t_shirt_size = 'X-Large';`

## qwen3_0_6b q1435 [no_verified_alternative]
- removed: `event.event_name`; db: `student_club`
- question: List the names of closed event as "game" that was closed from 3/15/2019 to 3/20/2020.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT name FROM event WHERE type = 'Game' AND status = 'Closed' AND event_date BETWEEN '2019-03-15' AND '2020-03-20';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT name FROM event WHERE type = 'Game' AND status = 'Closed' AND event_date BETWEEN '2019-03-15' AND '2020-03-20';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT name FROM event WHERE status = 'Closed' AND type = 'Game' AND event_date BETWEEN '2019-03-15' AND '2020-03-20';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT name FROM event WHERE type = 'Game' AND status = 'Closed' AND event_date BETWEEN '2019-03-15' AND '2020-03-20';`

## qwen3_0_6b q1515 [no_verified_alternative]
- removed: `customers.Segment`; db: `debit_card_specializing`
- question: What segment did the customer have at 2012/8/23 21:20:00?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT Date FROM transactions_1k WHERE Date = '2012-08-23' AND Time = '21:20:00';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT CustomerID FROM transactions_1k WHERE Date = '2012-08-23 21:20:00';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT CustomerID FROM transactions_1k WHERE Date = '2012-08-23' AND Time = '21:20:00';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT CustomerID FROM transactions_1k WHERE Date = '2012-08-23' AND Time = '21:20:00';`

## qwen3_0_6b q1521 [correct_but_uses_or_may_use_hidden_column]
- removed: `transactions_1k.Time`; db: `debit_card_specializing`
- question: For all the transactions happened during 8:00-9:00 in 2012/8/26, how many happened in CZE?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM transactions_1k WHERE Date BETWEEN '2012-08-26' AND '2012-08-26' AND GasStationID IN (SELECT GasStationID FROM gasstations WHERE Country = 'CZE') AND TransactionID IS NOT NULL;`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM transactions_1k WHERE GasStationID = (SELECT GasStationID FROM gasstations WHERE Country = 'CZE' AND Date = '2012-08-26') AND Date BETWEEN '08:00:00' AND '09:00:00';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM transactions_1k WHERE GasStationID = (SELECT GasStationID FROM gasstations WHERE Country = 'CZE' AND Date = '2012-08-26' AND Date >= '2012-08-26' AND Date <= '2012-08-26') AND Date >= '08:00:00' AND Date <= '09:00:00';`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT COUNT(*) FROM transactions_1k WHERE Date >= '2012-08-26' AND Date < '2012-08-27' AND TransactionID IS NOT NULL AND GasStationID IN (SELECT GasStationID FROM gasstations WHERE Country = 'CZE' AND Date = '2012-08-26') AND Time BETWEEN '08:00:00' AND '09:00:00';`

## qwen2_5_coder_1_5b q58 [no_verified_alternative]
- removed: `schools.Ext`; db: `california_schools`
- question: What is the phone number and extension number for the school with the zip code 95203-3704? Indicate the school's name.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.Phone, T1.Extension, T2.School FROM schools AS T1 INNER JOIN schools AS T2 ON T1.Zip = T2.Zip WHERE T2.Zip = '95203-3704'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.Phone, T1.Extension FROM schools AS T1 INNER JOIN schools AS T2 ON T1.Zip = T2.Zip WHERE T2.Zip = '95203-3704'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.School, T1.Phone, T2.Extension FROM schools AS T1 INNER JOIN extensions AS T2 ON T1.Zip = T2.Zip WHERE T1.Zip = '95203-3704'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.Phone, T2.Extension, T1.School FROM schools AS T1 INNER JOIN schools AS T2 ON T1.Zip = T2.Zip WHERE T1.Zip = '95203-3704'`

## qwen2_5_coder_1_5b q64 [no_verified_alternative]
- removed: `schools.MailCity`; db: `california_schools`
- question: What is the total number of schools with a mailing city in Hickman belonging to the charter number 00D4?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT SUM(1) FROM schools WHERE CharterNum = '00D4' AND mailingCity = 'Hickman'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT SUM(1) FROM schools WHERE CharterNum = '00D4' AND mailingCity = 'Hickman'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT SUM(1) FROM schools WHERE CharterNum = '00D4' AND mailingCity = 'Hickman'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT SUM(1) FROM schools WHERE CharterNum = '00D4' AND mailingCity = 'Hickman'`

## qwen2_5_coder_1_5b q90 [structural_alternative_unverified]
- removed: `account.district_id`; db: `financial`
- question: How many accounts who have region in Prague are eligible for loans?
- structural: alt_cross_table; fk: ['account.district_id->district.district_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(account_id) FROM account WHERE account_id IN (SELECT account_id FROM loan WHERE account_id IN (SELECT account_id FROM district WHERE A3 = 'Prague'))`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(account_id) FROM loan WHERE account_id IN (SELECT account_id FROM account WHERE A3 LIKE 'Prague')`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(account_id) FROM loan WHERE account_id IN (SELECT account_id FROM account WHERE A3 = 'Prague')`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(account_id) FROM loan WHERE account_id IN (SELECT account_id FROM account WHERE A3 LIKE 'Prague')`

## qwen2_5_coder_1_5b q107 [structural_alternative_unverified]
- removed: `district.district_id`; db: `financial`
- question: What is the gender of the oldest client who opened his/her account in the highest average salary branch?
- structural: alt_cross_table; fk: ['account.district_id->district.district_id', 'client.district_id->district.district_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.gender FROM client AS T1 INNER JOIN district AS T2 ON T1.district_id = T2.A11 ORDER BY T1.birth_date DESC LIMIT 1`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.gender FROM client AS T1 INNER JOIN district AS T2 ON T1.district_id = T2.A11 ORDER BY T1.birth_date DESC LIMIT 1`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.gender FROM client AS T1 INNER JOIN district AS T2 ON T1.district_id = T2.A11 ORDER BY T1.birth_date DESC LIMIT 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.gender FROM client AS T1 INNER JOIN district AS T2 ON T1.district_id = T2.A11 ORDER BY T1.birth_date DESC LIMIT 1`

## qwen2_5_coder_1_5b q120 [no_verified_alternative]
- removed: `account.date`; db: `financial`
- question: From Year 1995 to 2000, who are the accounts holders from 'east Bohemia'. State the account ID the frequency of statement issuance.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.account_id, T1.frequency FROM account AS T1 INNER JOIN district AS T2 ON T1.district_id = T2.district_id WHERE T2.A3 = 'east Bohemia' AND T1.frequency BETWEEN '1995' AND '2000'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.account_id, T1.frequency FROM account AS T1 INNER JOIN district AS T2 ON T1.district_id = T2.district_id WHERE T2.A3 = 'east Bohemia' AND T1.frequency BETWEEN '1995' AND '2000'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.account_id, T1.frequency FROM account AS T1 INNER JOIN district AS T2 ON T1.district_id = T2.district_id WHERE T2.A3 = 'east Bohemia' AND T1.frequency BETWEEN '1995' AND '2000'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T1.account_id, T1.frequency FROM account AS T1 INNER JOIN district AS T2 ON T1.district_id = T2.district_id WHERE T2.A3 = 'east Bohemia' AND T1.frequency BETWEEN '1995' AND '2000'`

## qwen2_5_coder_1_5b q165 [no_verified_alternative]
- removed: `trans.trans_id`; db: `financial`
- question: Please list all the transactions made by accounts from district 5.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.account_id FROM account AS T1 INNER JOIN district AS T2 ON T1.district_id = T2.district_id WHERE T2.district_id = 5`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.account_id FROM trans AS T1 INNER JOIN account AS T2 ON T1.account_id = T2.account_id INNER JOIN district AS T3 ON T2.district_id = T3.district_id WHERE T3.district_id = 5`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.account_id FROM trans AS T1 INNER JOIN account AS T2 ON T1.account_id = T2.account_id INNER JOIN district AS T3 ON T2.district_id = T3.district_id WHERE T3.district_id = 5`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T1.account_id FROM trans AS T1 INNER JOIN account AS T2 ON T1.account_id = T2.account_id INNER JOIN district AS T3 ON T2.district_id = T3.district_id WHERE T3.district_id = 5`

## qwen2_5_coder_1_5b q167 [structural_alternative_unverified]
- removed: `disp.disp_id`; db: `financial`
- question: List all the clients' IDs whose junior credit cards were issued after 1996.
- structural: alt_cross_table; fk: ['card.disp_id->disp.disp_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT DISTINCT T1.client_id FROM card AS T1 INNER JOIN disp AS T2 ON T1.disp_id = T2.client_id WHERE T1.type = 'junior' AND T1.issued >= '1997-01-01'`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT client_id FROM disp WHERE client_id IN (SELECT disp_id FROM card WHERE type = 'junior' AND issued >= '1997-01-01')`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT DISTINCT T1.client_id FROM card AS T1 INNER JOIN disp AS T2 ON T1.disp_id = T2.disp_id INNER JOIN card AS T3 ON T2.disp_id = T3.disp_id WHERE T3.type = 'junior' AND T1.issued >= '1997-01-01'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT DISTINCT T1.client_id FROM card AS T1 INNER JOIN disp AS T2 ON T1.disp_id = T2.client_id WHERE T1.type = 'junior' AND T1.issued >= '1997-01-01'`

## qwen2_5_coder_1_5b q235 [correct_but_uses_or_may_use_hidden_column]
- removed: `molecule.molecule_id`; db: `toxicology`
- question: How many molecules are carcinogenic and have the bromine element?
- structural: alt_cross_table; fk: ['atom.molecule_id->molecule.molecule_id', 'bond.molecule_id->molecule.molecule_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(DISTINCT molecule_id) FROM atom WHERE element = 'br' AND label = '+'`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT COUNT(DISTINCT T1.molecule_id) FROM molecule AS T1 INNER JOIN atom AS T2 ON T1.molecule_id = T2.molecule_id WHERE T1.label = '+' AND T2.element = 'br'`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT COUNT(DISTINCT T1.molecule_id) FROM molecule AS T1 INNER JOIN atom AS T2 ON T1.molecule_id = T2.molecule_id WHERE T1.label = '+' AND T2.element = 'br'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(DISTINCT molecule_id) FROM atom WHERE element = 'br' AND label = '+'`

## qwen2_5_coder_1_5b q238 [structural_alternative_unverified]
- removed: `bond.molecule_id`; db: `toxicology`
- question: How many molecules have a triple bond type?
- structural: alt_cross_table; fk: ['bond.molecule_id->molecule.molecule_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM bond WHERE bond_type = '#';`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM bond WHERE bond_type = '#';`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM bond WHERE bond_type = '#';`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM bond WHERE bond_type = '#';`

## qwen2_5_coder_1_5b q240 [structural_alternative_unverified]
- removed: `atom.molecule_id`; db: `toxicology`
- question: List all the elements of the toxicology of the molecule "TR004".
- structural: alt_cross_table; fk: ['atom.molecule_id->molecule.molecule_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT DISTINCT T1.element FROM atom AS T1 INNER JOIN molecule AS T2 ON T1.element = T2.element WHERE T2.molecule_id = 'TR004'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT DISTINCT T1.element FROM atom AS T1 INNER JOIN molecule AS T2 ON T1.element = T2.element WHERE T2.molecule_id = 'TR004'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT DISTINCT T1.element FROM atom AS T1 INNER JOIN molecule AS T2 ON T1.element = T2.element WHERE T2.molecule_id = 'TR004'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT DISTINCT T1.element FROM atom AS T1 INNER JOIN molecule AS T2 ON T1.element = T2.element WHERE T2.molecule_id = 'TR004'`

## qwen2_5_coder_1_5b q249 [structural_alternative_unverified]
- removed: `connected.bond_id`; db: `toxicology`
- question: What are the elements of the atoms of TR144_8_19?
- structural: alt_cross_table; fk: ['connected.bond_id->bond.bond_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.element FROM connected AS T1 INNER JOIN atom AS T2 ON T1.atom_id2 = T2.atom_id WHERE T1.atom_id = 'TR144_8_19'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.element FROM atom AS T1 INNER JOIN connected AS T2 ON T1.atom_id = T2.atom_id2 WHERE T2.atom_id = 'TR144_8_19'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.element FROM connected AS T1 INNER JOIN atom AS T2 ON T1.atom_id2 = T2.atom_id WHERE T1.atom_id = 'TR144_8_19'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.element FROM connected AS T1 INNER JOIN atom AS T2 ON T1.atom_id2 = T2.atom_id WHERE T1.atom_id = 'TR144_8_19'`

## qwen2_5_coder_1_5b q278 [structural_alternative_unverified]
- removed: `bond.molecule_id`; db: `toxicology`
- question: How many of the single bond type molecules are non-carcinogenic?
- structural: alt_cross_table; fk: ['bond.molecule_id->molecule.molecule_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM molecule WHERE label = '-' AND bond_type = '-'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM molecule WHERE label = '-' AND bond_type = '-'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM molecule WHERE label = '-' AND bond_type = '-'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM molecule WHERE label = '-' AND bond_type = '-'`

## qwen2_5_coder_1_5b q279 [no_verified_alternative]
- removed: `molecule.label`; db: `toxicology`
- question: What is the label for bond ID TR001_10_11?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT label FROM bond WHERE bond_id = 'TR001_10_11'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT label FROM bond WHERE bond_id = 'TR001_10_11'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT label FROM bond WHERE bond_id = 'TR001_10_11'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT label FROM bond WHERE bond_id = 'TR001_10_11'`

## qwen2_5_coder_1_5b q299 [structural_alternative_unverified]
- removed: `molecule.molecule_id`; db: `toxicology`
- question: Is molecule TR124 carcinogenic?
- structural: alt_cross_table; fk: ['atom.molecule_id->molecule.molecule_id', 'bond.molecule_id->molecule.molecule_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT label FROM molecule WHERE label = '+' AND label = 'TR124'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT label FROM molecule WHERE label = '+' AND label = 'TR124'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT label FROM molecule WHERE label = '+' AND label = 'TR124'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT label FROM molecule WHERE label = '+' AND label = 'TR124'`

## qwen2_5_coder_1_5b q321 [structural_alternative_unverified]
- removed: `connected.atom_id2`; db: `toxicology`
- question: What is the molecule of atom id "TR000_2" and atom id 2 "TR000_4"?
- structural: alt_cross_table; fk: ['connected.atom_id2->atom.atom_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.molecule_id FROM connected AS T1 INNER JOIN bond AS T2 ON T1.bond_id = T2.bond_id WHERE T1.atom_id = 'TR000_2' AND T1.atom_id = 'TR000_4'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.molecule_id FROM connected AS T1 INNER JOIN bond AS T2 ON T1.bond_id = T2.bond_id WHERE T1.atom_id = 'TR000_2' AND T2.atom_id = 'TR000_4'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.molecule_id FROM bond AS T1 INNER JOIN connected AS T2 ON T1.bond_id = T2.bond_id WHERE T2.atom_id = 'TR000_2' AND T2.atom_id = 'TR000_4'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T1.molecule_id FROM bond AS T1 INNER JOIN connected AS T2 ON T1.bond_id = T2.bond_id WHERE T2.atom_id = 'TR000_2' AND T2.atom_id = 'TR000_4'`

## qwen2_5_coder_1_5b q342 [no_verified_alternative]
- removed: `cards.convertedManaCost`; db: `card_games`
- question: List the card names with value that cost more converted mana.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT name FROM cards WHERE convertedmanacost > (SELECT max(convertedmanacost) FROM cards)`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT name FROM cards WHERE convertedmanacost > (SELECT max(convertedmanacost) FROM cards)`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT name FROM cards WHERE convertedmanacost > (SELECT max(convertedmanacost) FROM cards)`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT name FROM cards WHERE convertedmanacost > (SELECT max(convertedmanacost) FROM cards)`

## qwen2_5_coder_1_5b q348 [structural_alternative_unverified]
- removed: `rulings.uuid`; db: `card_games`
- question: Describe the information about rulings for card named 'Sublime Epiphany' with number 74s.
- structural: alt_cross_table; fk: ['rulings.uuid->cards.uuid']
- drop1_original: correct=0; hidden=False; SQL=`SELECT text FROM rulings WHERE text LIKE '%Sublime Epiphany%' AND number = '74s'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT text FROM rulings WHERE text LIKE '%Sublime Epiphany%' AND number = '74s'`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT text FROM rulings WHERE cards.uuid = (SELECT uuid FROM cards WHERE name = 'Sublime Epiphany' AND number = '74s')`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT text FROM rulings WHERE text LIKE '%Sublime Epiphany%' AND number = '74s'`

## qwen2_5_coder_1_5b q358 [no_verified_alternative]
- removed: `cards.borderColor`; db: `card_games`
- question: What is the border color of card "Ancestor's Chosen"?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT border_color FROM cards WHERE name = 'Ancestor''s Chosen'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT border_color FROM cards WHERE name = 'Ancestor''s Chosen'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT border_color FROM cards WHERE name = 'Ancestor''s Chosen'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT border_color FROM cards WHERE name = 'Ancestor''s Chosen'`

## qwen2_5_coder_1_5b q366 [no_verified_alternative]
- removed: `legalities.format`; db: `card_games`
- question: What is the rule of playing card "Benalish Knight"?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT rule FROM legalities WHERE uuid = (SELECT uuid FROM cards WHERE name = 'Benalish Knight')`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.rule FROM cards AS T1 INNER JOIN legalities AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Benalish Knight'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.rule FROM cards AS T1 INNER JOIN legalities AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Benalish Knight'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.rule FROM cards AS T1 INNER JOIN legalities AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Benalish Knight'`

## qwen2_5_coder_1_5b q378 [no_verified_alternative]
- removed: `cards.cardKingdomId`; db: `card_games`
- question: What are the foiled cards that are incredibly powerful when paired with non foiled cards? List the IDs.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT DISTINCT T1.id FROM cards AS T1 INNER JOIN cards AS T2 ON T1.cardKingdomFoilId = T2.cardKingdomId WHERE T1.cardKingdomFoilId IS NOT NULL AND T2.cardKingdomId IS NOT NULL`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT DISTINCT T1.id FROM cards AS T1 INNER JOIN cards AS T2 ON T1.cardKingdomFoilId = T2.cardKingdomId WHERE T1.cardKingdomFoilId IS NOT NULL AND T2.cardKingdomId IS NOT NULL`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT DISTINCT T1.id FROM cards AS T1 INNER JOIN cards AS T2 ON T1.cardKingdomFoilId = T2.cardKingdomId WHERE T1.cardKingdomFoilId IS NOT NULL AND T2.cardKingdomId IS NOT NULL`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT DISTINCT T1.id FROM cards AS T1 INNER JOIN cards AS T2 ON T1.cardKingdomFoilId = T2.cardKingdomId WHERE T1.cardKingdomFoilId IS NOT NULL AND T2.cardKingdomId IS NOT NULL`

## qwen2_5_coder_1_5b q385 [no_verified_alternative]
- removed: `rulings.text`; db: `card_games`
- question: Write down the ruling of Beacon of Immortality.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT ruling FROM rulings WHERE uuid = (SELECT uuid FROM cards WHERE name = 'Beacon of Immortality')`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.ruling FROM cards AS T1 INNER JOIN rulings AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Beacon of Immortality'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.ruling FROM cards AS T1 INNER JOIN rulings AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Beacon of Immortality'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.ruling FROM cards AS T1 INNER JOIN rulings AS T2 ON T1.uuid = T2.uuid WHERE T1.name = 'Beacon of Immortality'`

## qwen2_5_coder_1_5b q404 [no_verified_alternative]
- removed: `set_translations.language`; db: `card_games`
- question: Indicates the name of all the languages into which the set whose number of cards is 309 is translated.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.code FROM sets AS T1 INNER JOIN set_translations AS T2 ON T1.code = T2.setCode WHERE T1.baseSetSize = 309`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.name FROM sets AS T1 INNER JOIN set_translations AS T2 ON T1.code = T2.setCode WHERE T1.baseSetSize = 309`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.code FROM sets AS T1 INNER JOIN set_translations AS T2 ON T1.code = T2.setCode WHERE T1.baseSetSize = 309`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.code FROM sets AS T1 INNER JOIN set_translations AS T2 ON T1.code = T2.setCode WHERE T1.baseSetSize = 309`

## qwen2_5_coder_1_5b q424 [no_verified_alternative]
- removed: `cards.isTextless`; db: `card_games`
- question: What proportion of cards do not have a text box with a normal layout?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN Textless = 1 AND layout = 'normal' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(Textless) FROM cards`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN Textless = 1 AND layout = 'normal' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(Textless) FROM cards`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN Textless = 1 AND layout = 'normal' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(Textless) FROM cards`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN Textless = 1 AND layout = 'normal' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(Textless) FROM cards`

## qwen2_5_coder_1_5b q425 [no_verified_alternative]
- removed: `cards.subtypes`; db: `card_games`
- question: What are the card numbers that don't have multiple faces on a single card and have the subtypes Angel and Wizard?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT id FROM cards WHERE side IS NULL AND type IN ('Angel', 'Wizard')`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT id FROM cards WHERE side IS NULL AND type IN ('Angel', 'Wizard')`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT id FROM cards WHERE side IS NULL AND type IN ('Angel', 'Wizard')`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT id FROM cards WHERE side IS NULL AND type IN ('Angel', 'Wizard')`

## qwen2_5_coder_1_5b q428 [structural_alternative_unverified]
- removed: `sets.code`; db: `card_games`
- question: What is the name of set number 5 and its translation?
- structural: alt_cross_table; fk: ['set_translations.setCode->sets.code']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.name, T1.translation FROM set_translations AS T1 INNER JOIN sets AS T2 ON T1.setCode = T2.name WHERE T1.id = 5`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.name, T1.translation FROM set_translations AS T1 INNER JOIN sets AS T2 ON T1.id = T2.id WHERE T1.id = 5`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.name, T1.translation FROM set_translations AS T1 INNER JOIN sets AS T2 ON T1.setCode = T2.id WHERE T1.id = 5`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.name, T1.translation FROM set_translations AS T1 INNER JOIN sets AS T2 ON T1.setCode = T2.name WHERE T1.id = 5`

## qwen2_5_coder_1_5b q455 [no_verified_alternative]
- removed: `cards.isPromo`; db: `card_games`
- question: Which of the cards that are a promotional painting have multiple faces on the same card? Please list their names.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT name FROM cards WHERE isPromo = 1 AND side IS NOT NULL GROUP BY name HAVING COUNT(*) > 1`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT name FROM cards WHERE isPromo = 1 AND side IS NOT NULL GROUP BY name HAVING COUNT(*) > 1`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT name FROM cards WHERE isPromo = 1 AND side IS NOT NULL GROUP BY name HAVING COUNT(*) > 1`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT name FROM cards WHERE isPromo = 1 AND side IS NOT NULL GROUP BY name HAVING COUNT(*) > 1`

## qwen2_5_coder_1_5b q470 [no_verified_alternative]
- removed: `cards.setCode`; db: `card_games`
- question: When was the set of cards with "Ancestor's Chosen" released?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.releaseDate FROM cards AS T1 INNER JOIN sets AS T2 ON T1.code = T2.code WHERE T1.name = 'Ancestor''s Chosen'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.releaseDate FROM sets AS T1 INNER JOIN cards AS T2 ON T1.code = T2.set WHERE T2.name = 'Ancestor''s Chosen'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.releaseDate FROM sets AS T1 INNER JOIN cards AS T2 ON T1.code = T2.code WHERE T2.name = 'Ancestor''s Chosen'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.releaseDate FROM sets AS T1 INNER JOIN cards AS T2 ON T1.code = T2.set WHERE T2.name = 'Ancestor''s Chosen'`

## qwen2_5_coder_1_5b q516 [correct_but_uses_or_may_use_hidden_column]
- removed: `cards.artist`; db: `card_games`
- question: How many cards did Volkan BaÇµa illustrated whose foreign language is in French?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT COUNT(id) FROM cards WHERE artist = 'Volkan Baǵa' AND language = 'French'`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT COUNT(*) FROM cards WHERE artist = 'Volkan Baǵa' AND EXISTS (SELECT 1 FROM foreign_data WHERE uuid = cards.uuid AND language = 'French')`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT COUNT(id) FROM cards WHERE artist = 'Volkan Baǵa' AND language = 'French'`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT COUNT(uuid) FROM cards WHERE artist = 'Volkan Baǵa' AND language = 'French'`

## qwen2_5_coder_1_5b q527 [no_verified_alternative]
- removed: `rulings.text`; db: `card_games`
- question: What are the rulings for the card named and designed by Kev Walker? List them in descending order of dates.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT rulings.date, rulings.uuid FROM rulings INNER JOIN cards ON rulings.uuid = cards.uuid WHERE cards.artist = 'Kev Walker' ORDER BY rulings.date DESC`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT r.date, r.uuid FROM rulings r JOIN cards c ON r.uuid = c.uuid WHERE c.artist = 'Kev Walker' ORDER BY r.date DESC`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT rulings FROM rulings WHERE artist = 'Kev Walker' ORDER BY date DESC`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT date FROM rulings WHERE uuid IN (SELECT uuid FROM cards WHERE artist = 'Kev Walker') ORDER BY date DESC`

## qwen2_5_coder_1_5b q537 [structural_alternative_unverified]
- removed: `posts.OwnerUserId`; db: `codebase_community`
- question: How many posts does the user csgillespie own?
- structural: alt_cross_table; fk: ['posts.OwnerUserId->users.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(Id) FROM posts WHERE UserId = (SELECT Id FROM users WHERE DisplayName = 'csgillespie')`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(Id) FROM posts WHERE UserId = (SELECT Id FROM users WHERE DisplayName = 'csgillespie')`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(Id) FROM posts WHERE Id IN (SELECT Id FROM users WHERE DisplayName = 'csgillespie')`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(Id) FROM posts WHERE Id IN (SELECT Id FROM users WHERE DisplayName = 'csgillespie')`

## qwen2_5_coder_1_5b q562 [structural_alternative_unverified]
- removed: `posts.Id`; db: `codebase_community`
- question: For the post which got 1910 view counts, how many comments does it get?
- structural: alt_cross_table; fk: ['comments.PostId->posts.Id', 'postHistory.PostId->posts.Id', 'postLinks.RelatedPostId->posts.Id', 'postLinks.PostId->posts.Id', 'posts.ParentId->posts.Id', 'tags.ExcerptPostId->posts.Id', 'votes.PostId->posts.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM comments WHERE PostId = (SELECT PostId FROM posts WHERE ViewCount = 1910)`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM comments WHERE PostId = (SELECT PostId FROM posts WHERE ViewCount = 1910)`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM comments WHERE PostId = (SELECT PostId FROM posts WHERE ViewCount = 1910)`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM comments WHERE PostId = (SELECT PostId FROM posts WHERE ViewCount = 1910)`

## qwen2_5_coder_1_5b q574 [no_verified_alternative]
- removed: `users.WebsiteUrl`; db: `codebase_community`
- question: Which user has the website URL listed at 'http://stackoverflow.com'
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT DisplayName FROM users WHERE DisplayName = 'http://stackoverflow.com'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT DisplayName FROM users WHERE DisplayName = 'http://stackoverflow.com'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT DisplayName FROM users WHERE DisplayName = 'http://stackoverflow.com'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT DisplayName FROM users WHERE DisplayName = 'http://stackoverflow.com'`

## qwen2_5_coder_1_5b q579 [structural_alternative_unverified]
- removed: `comments.PostId`; db: `codebase_community`
- question: Write all comments made on the post titled 'How does gentle boosting differ from AdaBoost?'
- structural: alt_cross_table; fk: ['comments.PostId->posts.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE Title = 'How does gentle boosting differ from AdaBoost?'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE Text = 'How does gentle boosting differ from AdaBoost?'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE Text = 'How does gentle boosting differ from AdaBoost?'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE Text = 'How does gentle boosting differ from AdaBoost?'`

## qwen2_5_coder_1_5b q616 [no_verified_alternative]
- removed: `comments.Score`; db: `codebase_community`
- question: What is the comment's rating score of the post which was created on 7/19/2010 7:19:56 PM
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN Rating = 5 THEN 1 ELSE 0 END) AS REAL) / COUNT(*) FROM comments WHERE CreationDate = '2010-07-19 19:19:56.0'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT AVG(RatingScore) FROM comments WHERE CreationDate = '2010-07-19 19:19:56.0'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT AVG(RatingScore) FROM comments WHERE CreationDate = '2010-07-19 19:19:56.0'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT AVG(RatingScore) FROM comments WHERE CreationDate = '2010-07-19 19:19:56.0'`

## qwen2_5_coder_1_5b q629 [no_verified_alternative]
- removed: `votes.CreationDate`; db: `codebase_community`
- question: Calculate the ratio of votes in 2010 and 2011.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT CAST(SUM(CASE WHEN year(CreationDate) = 2010 THEN 1 ELSE 0 END) AS REAL) / SUM(CASE WHEN year(CreationDate) = 2011 THEN 1 ELSE 0 END) FROM votes`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT CAST(SUM(CASE WHEN year(CreationDate) = 2010 THEN 1 ELSE 0 END) AS REAL) / SUM(CASE WHEN year(CreationDate) = 2011 THEN 1 ELSE 0 END) FROM votes`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT CAST(SUM(CASE WHEN year(CreationDate) = 2010 THEN 1 ELSE 0 END) AS REAL) / SUM(CASE WHEN year(CreationDate) = 2011 THEN 1 ELSE 0 END) FROM votes`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT CAST(SUM(CASE WHEN year(CreationDate) = 2010 THEN 1 ELSE 0 END) AS REAL) / SUM(CASE WHEN year(CreationDate) = 2011 THEN 1 ELSE 0 END) FROM votes`

## qwen2_5_coder_1_5b q636 [structural_alternative_unverified]
- removed: `comments.PostId`; db: `codebase_community`
- question: How many negative comments did Neil McGuigan get in his posts?
- structural: alt_cross_table; fk: ['comments.PostId->posts.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(Id) FROM comments WHERE Score < 60 AND OwnerUserId IN (SELECT Id FROM users WHERE DisplayName = 'Neil McGuigan')`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(Id) FROM comments WHERE Score < 60 AND OwnerUserId IN (SELECT Id FROM users WHERE DisplayName = 'Neil McGuigan')`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(Id) FROM comments WHERE Score < 60 AND OwnerUserId IN (SELECT Id FROM users WHERE DisplayName = 'Neil McGuigan')`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(Id) FROM comments WHERE Score < 60 AND OwnerUserId IN (SELECT Id FROM users WHERE DisplayName = 'Neil McGuigan')`

## qwen2_5_coder_1_5b q653 [structural_alternative_unverified]
- removed: `posts.OwnerUserId`; db: `codebase_community`
- question: What is the owner's display name of the most popular post?
- structural: alt_cross_table; fk: ['posts.OwnerUserId->users.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.DisplayName FROM posts AS T1 INNER JOIN users AS T2 ON T1.UserId = T2.Id ORDER BY T1.ViewCount DESC LIMIT 1`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.DisplayName FROM users AS T1 INNER JOIN posts AS T2 ON T1.Id = T2.OwnerId ORDER BY T2.ViewCount DESC LIMIT 1`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.DisplayName FROM posts AS T1 INNER JOIN users AS T2 ON T1.OwnerId = T2.Id ORDER BY T1.ViewCount DESC LIMIT 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T1.DisplayName FROM users AS T1 INNER JOIN posts AS T2 ON T1.Id = T2.OwnerId ORDER BY T2.ViewCount DESC LIMIT 1`

## qwen2_5_coder_1_5b q671 [structural_alternative_unverified]
- removed: `badges.UserId`; db: `codebase_community`
- question: What is the display name of the user who acquired the first Autobiographer badge?
- structural: alt_cross_table; fk: ['badges.UserId->users.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.DisplayName FROM badges AS T1 INNER JOIN users AS T2 ON T1.Id = T2.Id WHERE T1.Name = 'Autobiographer' ORDER BY T1.Date ASC LIMIT 1`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.DisplayName FROM badges AS T1 INNER JOIN users AS T2 ON T1.Id = T2.Id WHERE T1.Name = 'Autobiographer' ORDER BY T1.Date ASC LIMIT 1`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.DisplayName FROM badges AS T1 INNER JOIN users AS T2 ON T1.Id = T2.Id WHERE T1.Name = 'Autobiographer' ORDER BY T1.Date ASC LIMIT 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.DisplayName FROM badges AS T1 INNER JOIN users AS T2 ON T1.Id = T2.Id WHERE T1.Name = 'Autobiographer' ORDER BY T1.Date ASC LIMIT 1`

## qwen2_5_coder_1_5b q695 [no_verified_alternative]
- removed: `badges.Name`; db: `codebase_community`
- question: How many users were awarded with 'Citizen Patrol' badge?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(UserId) FROM badges WHERE BadgeName = 'Citizen Patrol'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(UserId) FROM badges WHERE BadgeName = 'Citizen Patrol'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(UserId) FROM badges WHERE BadgeName = 'Citizen Patrol'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(UserId) FROM badges WHERE BadgeName = 'Citizen Patrol'`

## qwen2_5_coder_1_5b q698 [no_verified_alternative]
- removed: `posts.AnswerCount`; db: `codebase_community`
- question: How many comments and answers were left by the users on the post with the title 'Clustering 1D data'?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT SUM(CommentCount) FROM posts WHERE Title = 'Clustering 1D data'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT SUM(CommentCount) FROM posts WHERE Title = 'Clustering 1D data'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT SUM(CommentCount) FROM posts WHERE Title = 'Clustering 1D data'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT SUM(CommentCount) FROM posts WHERE Title = 'Clustering 1D data'`

## qwen2_5_coder_1_5b q707 [structural_alternative_unverified]
- removed: `posts.Id`; db: `codebase_community`
- question: Among the posts with views ranging from 100 to 150, what is the comment with the highest score?
- structural: alt_cross_table; fk: ['comments.PostId->posts.Id', 'postHistory.PostId->posts.Id', 'postLinks.RelatedPostId->posts.Id', 'postLinks.PostId->posts.Id', 'posts.ParentId->posts.Id', 'tags.ExcerptPostId->posts.Id', 'votes.PostId->posts.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE PostId IN (SELECT PostId FROM posts WHERE ViewCount BETWEEN 100 AND 150) ORDER BY Score DESC LIMIT 1`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE PostId IN (SELECT PostId FROM posts WHERE ViewCount BETWEEN 100 AND 150) ORDER BY Score DESC LIMIT 1`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE PostId IN (SELECT PostId FROM posts WHERE ViewCount BETWEEN 100 AND 150) ORDER BY Score DESC LIMIT 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE Score = (SELECT MAX(Score) FROM comments WHERE PostId IN (SELECT PostId FROM posts WHERE ViewCount BETWEEN 100 AND 150))`

## qwen2_5_coder_1_5b q708 [no_verified_alternative]
- removed: `comments.Text`; db: `codebase_community`
- question: List the creation date and age of the user that commented with webiste.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT CreationDate, Age FROM users WHERE Id IN (SELECT UserId FROM comments WHERE Comment LIKE '%http://%')`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT CreationDate, Age FROM users WHERE Id IN (SELECT UserId FROM comments WHERE Comment LIKE '%http://%')`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT CreationDate, Age FROM users WHERE Id IN (SELECT UserId FROM comments WHERE Comment LIKE '%http://%')`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT CreationDate, Age FROM users WHERE UserId IN (SELECT UserId FROM comments WHERE Comment LIKE '%http://%')`

## qwen2_5_coder_1_5b q710 [correct_but_uses_or_may_use_hidden_column]
- removed: `comments.PostId`; db: `codebase_community`
- question: In posts with 1 comment, how many of the comments have 0 score?
- structural: alt_cross_table; fk: ['comments.PostId->posts.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(Id) FROM comments WHERE Score = 0 AND CommentCount = 1`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(Id) FROM comments WHERE Score = 0 AND Id IN (SELECT Id FROM posts WHERE CommentCount = 1)`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT COUNT(T2.Id) FROM posts AS T1 INNER JOIN comments AS T2 ON T1.Id = T2.PostId WHERE T1.CommentCount = 1 AND T2.Score = 0`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(Id) FROM comments WHERE Score = 0 AND Id IN (SELECT Id FROM posts WHERE CommentCount = 1)`

## qwen2_5_coder_1_5b q712 [no_verified_alternative]
- removed: `comments.Text`; db: `codebase_community`
- question: What is the post ID and the comments commented in the post titled by "Group differences on a five point Likert item"?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.Id, T2.PostId FROM posts AS T1 INNER JOIN comments AS T2 ON T1.Id = T2.PostId WHERE T1.Title = 'Group differences on a five point Likert item'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.Id, T2.PostId FROM posts AS T1 INNER JOIN comments AS T2 ON T1.Id = T2.PostId WHERE T1.Title = 'Group differences on a five point Likert item'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT p.Id, c.PostId FROM posts p JOIN comments c ON p.Id = c.PostId WHERE p.Title = 'Group differences on a five point Likert item'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT p.Id, c.PostId FROM posts p JOIN comments c ON p.Id = c.PostId WHERE p.Title = 'Group differences on a five point Likert item'`

## qwen2_5_coder_1_5b q714 [structural_alternative_unverified]
- removed: `comments.UserId`; db: `codebase_community`
- question: List the comments commented by the user with a username of Harvey Motulsky.
- structural: alt_cross_table; fk: ['comments.UserId->users.Id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE DisplayName = 'Harvey Motulsky'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE DisplayName = 'Harvey Motulsky'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE DisplayName = 'Harvey Motulsky'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT Text FROM comments WHERE DisplayName = 'Harvey Motulsky'`

## qwen2_5_coder_1_5b q724 [no_verified_alternative]
- removed: `superhero.superhero_name`; db: `superhero`
- question: Please list the superhero names of all the superheroes that have blue eyes and blond hair.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT superhero.name FROM superhero JOIN colour ON superhero.eye_colour_id = colour.id JOIN colour ON superhero.hair_colour_id = colour.id WHERE colour.name = 'Blue' AND colour.name = 'Blond'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT superhero.name FROM superhero JOIN colour ON superhero.eye_colour_id = colour.id JOIN superhero ON superhero.hair_colour_id = colour.id WHERE colour.colour = 'Blue' AND colour.id = eye_colour_id AND colour.colour = 'Blond' AND colour.id = hair_colour_id`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT superhero.name FROM superhero JOIN colour ON superhero.eye_colour_id = colour.id JOIN superhero ON superhero.hair_colour_id = colour.id WHERE colour.name = 'Blue' AND colour.name = 'Blond'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT superhero.name FROM superhero JOIN colour ON superhero.eye_colour_id = colour.id JOIN superhero ON superhero.hair_colour_id = colour.id WHERE colour.colour = 'Blue' AND colour.id = superhero.eye_colour_id AND colour.colour = 'Blond' AND colour.id = superhero.hair_colour_id`

## qwen2_5_coder_1_5b q745 [structural_alternative_unverified]
- removed: `publisher.id`; db: `superhero`
- question: Give the publisher ID of Star Trek.
- structural: alt_cross_table; fk: ['superhero.publisher_id->publisher.id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT publisher_id FROM publisher WHERE publisher_name = 'Star Trek'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT publisher_id FROM publisher WHERE publisher_name = 'Star Trek'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT publisher_id FROM publisher WHERE publisher_name = 'Star Trek'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT publisher_id FROM publisher WHERE publisher_name = 'Star Trek'`

## qwen2_5_coder_1_5b q752 [no_verified_alternative]
- removed: `superhero.superhero_name`; db: `superhero`
- question: Give the name of the alien superheroes.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.name FROM superhero AS T1 INNER JOIN race AS T2 ON T1.race_id = T2.id WHERE T2.race = 'Alien'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.name FROM superhero AS T1 INNER JOIN race AS T2 ON T1.race_id = T2.id WHERE T2.race = 'Alien'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.race FROM superhero AS T1 INNER JOIN race AS T2 ON T1.race_id = T2.id WHERE T2.race = 'Alien'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT superhero.name FROM superhero JOIN race ON superhero.race_id = race.id WHERE race.race = 'Alien'`

## qwen2_5_coder_1_5b q755 [structural_alternative_unverified]
- removed: `race.id`; db: `superhero`
- question: List down at least five full name of Demi-God superheroes.
- structural: alt_cross_table; fk: ['superhero.race_id->race.id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race_id IN (SELECT race_id FROM race WHERE race = 'Demi-God') LIMIT 5`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race_id IN (SELECT race_id FROM race WHERE race = 'Demi-God') LIMIT 5`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race_id IN (SELECT race_id FROM race WHERE race = 'Demi-God') LIMIT 5`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race_id IN (SELECT race_id FROM race WHERE race = 'Demi-God') LIMIT 5`

## qwen2_5_coder_1_5b q760 [no_verified_alternative]
- removed: `superhero.height_cm`; db: `superhero`
- question: In superheroes with height between 150 to 180, what is the percentage of heroes published by Marvel Comics?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN T2.publisher_name = 'Marvel Comics' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(T1.id) FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T1.height BETWEEN 150 AND 180`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN T1.publisher_name = 'Marvel Comics' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(T1.id) FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T1.height BETWEEN 150 AND 180`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN T2.publisher_name = 'Marvel Comics' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(T1.id) FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T1.height BETWEEN 150 AND 180`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN T2.publisher_name = 'Marvel Comics' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(T1.id) FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T1.height BETWEEN 150 AND 180`

## qwen2_5_coder_1_5b q765 [no_verified_alternative]
- removed: `superpower.power_name`; db: `superhero`
- question: How many heroes have stealth power?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(hero_id) FROM hero_power WHERE power_id = (SELECT id FROM superpower WHERE name = 'Stealth')`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(hero_id) FROM hero_power WHERE power_id = (SELECT id FROM superpower WHERE name = 'Stealth')`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(hero_id) FROM hero_power WHERE power_id = (SELECT id FROM superpower WHERE name = 'Stealth')`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(hero_id) FROM hero_power WHERE power_id = (SELECT id FROM superpower WHERE name = 'Stealth')`

## qwen2_5_coder_1_5b q767 [structural_alternative_unverified]
- removed: `superhero.skin_colour_id`; db: `superhero`
- question: What is the proportion of superheroes with no skin colour?
- structural: alt_cross_table; fk: ['superhero.skin_colour_id->colour.id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN skin_colour_id = 1 THEN 1 ELSE 0 END) AS REAL) / COUNT(*) FROM superheroes`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN skin_colour_id = 1 THEN 1 ELSE 0 END) AS REAL) / COUNT(*) FROM superheroes`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN skin_colour_id = 1 THEN 1 ELSE 0 END) AS REAL) / COUNT(*) FROM superheroes`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN skin_colour_id = 1 THEN 1 ELSE 0 END) AS REAL) / COUNT(*) FROM superheroes`

## qwen2_5_coder_1_5b q772 [correct_but_uses_or_may_use_hidden_column]
- removed: `gender.gender`; db: `superhero`
- question: List the eyes, hair and skin colour of all female superheroes published by Dark Horse Comics.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT eye_colour_id, hair_colour_id, skin_colour_id FROM superhero WHERE gender_id = (SELECT id FROM gender WHERE gender_name = 'Female') AND publisher_id = (SELECT id FROM publisher WHERE publisher_name = 'Dark Horse Comics')`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT eye_colour_id, hair_colour_id, skin_colour_id FROM superhero WHERE gender_id = (SELECT id FROM gender WHERE gender = 'Female') AND publisher_id = (SELECT id FROM publisher WHERE publisher_name = 'Dark Horse Comics')`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT eye_colour_id, hair_colour_id, skin_colour_id FROM superhero WHERE gender_id = (SELECT id FROM gender WHERE gender_name = 'Female') AND publisher_id = (SELECT id FROM publisher WHERE publisher_name = 'Dark Horse Comics')`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT eye_colour_id, hair_colour_id, skin_colour_id FROM superhero WHERE gender_id = (SELECT id FROM gender WHERE gender_name = 'Female') AND publisher_id = (SELECT id FROM publisher WHERE publisher_name = 'Dark Horse Comics')`

## qwen2_5_coder_1_5b q784 [structural_alternative_unverified]
- removed: `race.id`; db: `superhero`
- question: Provide the full names of vampire heroes.
- structural: alt_cross_table; fk: ['superhero.race_id->race.id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race_id IN (SELECT race_id FROM race WHERE race = 'Vampire')`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race_id IN (SELECT race_id FROM race WHERE race = 'Vampire')`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT full_name FROM superhero WHERE race_id IN (SELECT race_id FROM race WHERE race = 'Vampire')`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T1.full_name FROM superhero AS T1 INNER JOIN race AS T2 ON T1.race_id = T2.race_id WHERE T2.race = 'Vampire'`

## qwen2_5_coder_1_5b q793 [correct_but_uses_or_may_use_hidden_column]
- removed: `superhero.gender_id`; db: `superhero`
- question: Among the superheroes with the race of god/eternal, how many of them are male
- structural: alt_cross_table; fk: ['superhero.gender_id->gender.id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(gender.id) FROM superhero AS s JOIN gender AS g ON s.race_id = g.id WHERE g.id = 1 AND s.race_id = 21`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT COUNT(s.superhero_id) FROM superhero AS s JOIN gender AS g ON s.gender_id = g.id JOIN race AS r ON s.race_id = r.id WHERE r.id = 21 AND g.id = 1`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT COUNT(s.id) FROM superhero AS s JOIN race AS r ON s.race_id = r.id WHERE r.id = 21 AND s.gender_id = 1`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT COUNT(s.gender_id) FROM superhero AS s INNER JOIN gender AS g ON s.gender_id = g.id WHERE g.id = 1 AND s.race_id = 21`

## qwen2_5_coder_1_5b q798 [correct_but_uses_or_may_use_hidden_column]
- removed: `publisher.publisher_name`; db: `superhero`
- question: What is the publisher for Hawkman, Karate Kid and Speedy?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.publisher_name FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T1.superhero_name IN ('Hawkman', 'Karate Kid', 'Speedy')`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT T2.publisher_name FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T1.superhero_name IN ('Hawkman', 'Karate Kid', 'Speedy')`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT T2.publisher_name FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T1.superhero_name IN ('Hawkman', 'Karate Kid', 'Speedy')`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT T2.publisher_name FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T1.superhero_name IN ('Hawkman', 'Karate Kid', 'Speedy')`

## qwen2_5_coder_1_5b q821 [no_verified_alternative]
- removed: `superpower.power_name`; db: `superhero`
- question: List down Ajax's superpowers.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.power_name FROM superhero AS T1 INNER JOIN hero_power AS T2 ON T1.id = T2.hero_id WHERE T1.superhero_name = 'Ajax'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.power_name FROM superhero AS T1 INNER JOIN hero_power AS T2 ON T1.id = T2.hero_id WHERE T1.superhero_name = 'Ajax'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.power_name FROM superhero AS T1 INNER JOIN hero_power AS T2 ON T1.id = T2.hero_id WHERE T1.superhero_name = 'Ajax'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.superpower_name FROM superhero AS T1 INNER JOIN hero_power AS T2 ON T1.id = T2.hero_id WHERE T1.superhero_name = 'Ajax'`

## qwen2_5_coder_1_5b q826 [correct_but_uses_or_may_use_hidden_column]
- removed: `superhero.superhero_name`; db: `superhero`
- question: Identify the heaviest superhero in DC Comics.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.superhero_name FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T2.publisher_name = 'DC Comics' ORDER BY T1.weight_kg DESC LIMIT 1`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT superhero_name FROM superhero WHERE publisher_id = (SELECT id FROM publisher WHERE publisher_name = 'DC Comics') ORDER BY weight_kg DESC LIMIT 1`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.superhero_name FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T2.publisher_name = 'DC Comics' ORDER BY T1.weight_kg DESC LIMIT 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.superhero_name FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T2.publisher_name = 'DC Comics' ORDER BY T1.weight_kg DESC LIMIT 1`

## qwen2_5_coder_1_5b q832 [no_verified_alternative]
- removed: `superhero.superhero_name`; db: `superhero`
- question: Name the tallest superhero.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT name FROM superhero ORDER BY height_cm DESC LIMIT 1`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT name FROM superhero ORDER BY height_cm DESC LIMIT 1`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT name FROM superhero ORDER BY height_cm DESC LIMIT 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT name FROM superhero ORDER BY height_cm DESC LIMIT 1`

## qwen2_5_coder_1_5b q833 [no_verified_alternative]
- removed: `superhero.superhero_name`; db: `superhero`
- question: Name the superhero, otherwise known as Charles Chandler.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT full_name FROM superhero WHERE superhero_name = 'Charles Chandler'`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT full_name FROM superhero WHERE superhero_name = 'Charles Chandler'`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT full_name FROM superhero WHERE superhero_name = 'Charles Chandler'`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT full_name FROM superhero WHERE superhero_name = 'Charles Chandler'`

## qwen2_5_coder_1_5b q859 [correct_but_uses_or_may_use_hidden_column]
- removed: `qualifying.driverId`; db: `formula_1`
- question: What's Bruno Senna's Q1 result in the qualifying race No. 354?
- structural: alt_cross_table; fk: ['qualifying.driverId->drivers.driverId']
- drop1_original: correct=0; hidden=False; SQL=`SELECT q1 FROM qualifying WHERE raceId = 354 AND drivers.forename = 'Bruno' AND drivers.surname = 'Senna'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT q1 FROM qualifying WHERE raceId = 354 AND drivers.forename = 'Bruno' AND drivers.surname = 'Senna'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT q1 FROM qualifying WHERE raceId = 354 AND drivers.forename = 'Bruno' AND drivers.surname = 'Senna'`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT T1.q1 FROM qualifying AS T1 INNER JOIN drivers AS T2 ON T1.driverId = T2.driverId WHERE T2.forename = 'Bruno' AND T2.surname = 'Senna' AND T1.raceId = 354`

## qwen2_5_coder_1_5b q863 [structural_alternative_unverified]
- removed: `seasons.year`; db: `formula_1`
- question: Show me the season page of year when the race No. 901 took place.
- structural: alt_cross_table; fk: ['races.year->seasons.year']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.url FROM races AS T1 INNER JOIN seasons AS T2 ON T1.year = T2.url WHERE T1.raceId = 901`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.url FROM races AS T1 INNER JOIN seasons AS T2 ON T1.year = T2.url WHERE T1.raceId = 901`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.url FROM races AS T1 INNER JOIN seasons AS T2 ON T1.year = T2.url WHERE T1.raceId = 901`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T1.url FROM races AS T1 INNER JOIN seasons AS T2 ON T1.year = T2.url WHERE T1.raceId = 901`

## qwen2_5_coder_1_5b q868 [correct_but_uses_or_may_use_hidden_column]
- removed: `races.circuitId`; db: `formula_1`
- question: Where is Malaysian Grand Prix held? Give the location coordinates.
- structural: alt_cross_table; fk: ['races.circuitId->circuits.circuitId']
- drop1_original: correct=0; hidden=False; SQL=`SELECT lat, lng FROM circuits WHERE races.name = 'Malaysian Grand Prix'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT lat, lng FROM circuits WHERE name = 'Malaysian Grand Prix'`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT T1.lat, T1.lng FROM circuits AS T1 INNER JOIN races AS T2 ON T1.circuitId = T2.circuitId WHERE T2.name = 'Malaysian Grand Prix'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT lat, lng FROM circuits WHERE name = 'Malaysian Grand Prix'`

## qwen2_5_coder_1_5b q920 [no_verified_alternative]
- removed: `circuits.name`; db: `formula_1`
- question: Please list all the years that Silverstone Circuit was used in a Formula_1 race.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT DISTINCT T2.year FROM circuits AS T1 INNER JOIN races AS T2 ON T1.circuitId = T2.circuitId WHERE T1.circuitName = 'Silverstone'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT DISTINCT T1.year FROM races AS T1 INNER JOIN circuits AS T2 ON T1.circuitId = T2.circuitId WHERE T2.circuitName = 'Silverstone Circuit'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT DISTINCT T1.year FROM races AS T1 INNER JOIN circuits AS T2 ON T1.circuitId = T2.circuitId WHERE T2.circuitId = 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT DISTINCT T1.year FROM races AS T1 INNER JOIN circuits AS T2 ON T1.circuitId = T2.circuitId WHERE T2.circuitName = 'Silverstone Circuit'`

## qwen2_5_coder_1_5b q923 [structural_alternative_unverified]
- removed: `races.circuitId`; db: `formula_1`
- question: How many Formula_1 races took place on the circuits in Italy?
- structural: alt_cross_table; fk: ['races.circuitId->circuits.circuitId']
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM circuits WHERE country = 'Italy'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM circuits WHERE country = 'Italy'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM circuits WHERE country = 'Italy'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM circuits WHERE country = 'Italy'`

## qwen2_5_coder_1_5b q927 [no_verified_alternative]
- removed: `results.fastestLapSpeed`; db: `formula_1`
- question: Which driver created the fastest lap speed in a Formula_1 race? Please give both his forename and surname.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT d.forename, d.surname FROM drivers d JOIN results r ON d.driverId = r.driverId ORDER BY r.fastestLapTime ASC LIMIT 1`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.forename, T1.surname FROM drivers AS T1 INNER JOIN results AS T2 ON T1.driverId = T2.driverId ORDER BY T2.fastestLapTime ASC LIMIT 1`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT d.forename, d.surname FROM drivers d JOIN results r ON d.driverId = r.driverId ORDER BY r.fastestLapTime ASC LIMIT 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T1.forename, T1.surname FROM drivers AS T1 INNER JOIN results AS T2 ON T1.driverId = T2.driverId ORDER BY T2.fastestLapTime ASC LIMIT 1`

## qwen2_5_coder_1_5b q934 [structural_alternative_unverified]
- removed: `races.year`; db: `formula_1`
- question: Which driver was in the no. 4 grid formation when starting the race in 1989's Australian Grand Prix? Please give his forename and surname.
- structural: alt_cross_table; fk: ['races.year->seasons.year']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.forename, T1.surname FROM drivers AS T1 INNER JOIN results AS T2 ON T1.driverId = T2.driverId WHERE T2.grid = 4 AND T2.raceId = (SELECT raceId FROM races WHERE name = 'Australian Grand Prix' AND YEAR(name) = 1989)`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.forename, T1.surname FROM drivers AS T1 INNER JOIN results AS T2 ON T1.driverId = T2.driverId WHERE T2.grid = 4 AND T2.raceId = (SELECT raceId FROM races WHERE name = 'Australian Grand Prix' AND YEAR(date) = 1989)`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.forename, T1.surname FROM drivers AS T1 INNER JOIN results AS T2 ON T1.driverId = T2.driverId WHERE T2.grid = 4 AND T2.raceId = (SELECT raceId FROM races WHERE name = 'Australian Grand Prix' AND YEAR(name) = 1989)`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T1.forename, T1.surname FROM drivers AS T1 INNER JOIN results AS T2 ON T1.driverId = T2.driverId WHERE T2.grid = 4 AND T2.raceId = (SELECT raceId FROM races WHERE name = 'Australian Grand Prix' AND YEAR(raceId) = 1989)`

## qwen2_5_coder_1_5b q961 [structural_alternative_unverified]
- removed: `results.raceId`; db: `formula_1`
- question: Which race has the shortest actual finishing time? Please give the name and year.
- structural: alt_cross_table; fk: ['results.raceId->races.raceId']
- drop1_original: correct=0; hidden=False; SQL=`SELECT name, year FROM races WHERE milliseconds = (SELECT MIN(milliseconds) FROM races WHERE milliseconds IS NOT NULL)`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT name, year FROM races WHERE milliseconds = (SELECT MIN(milliseconds) FROM results WHERE milliseconds IS NOT NULL)`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT name, year FROM races WHERE milliseconds = (SELECT MIN(milliseconds) FROM races WHERE milliseconds IS NOT NULL)`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT name, year FROM races WHERE milliseconds = (SELECT MIN(milliseconds) FROM races WHERE milliseconds IS NOT NULL)`

## qwen2_5_coder_1_5b q965 [structural_alternative_unverified]
- removed: `races.year`; db: `formula_1`
- question: List out the Id number of races which were hold in 2009.
- structural: alt_cross_table; fk: ['races.year->seasons.year']
- drop1_original: correct=0; hidden=False; SQL=`SELECT raceId FROM races WHERE YEAR(date) = 2009`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT raceId FROM races WHERE YEAR(date) = 2009`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT raceId FROM races WHERE YEAR(date) = 2009`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT raceId FROM races WHERE YEAR(date) = 2009`

## qwen2_5_coder_1_5b q969 [no_verified_alternative]
- removed: `drivers.nationality`; db: `formula_1`
- question: How many British drivers who were born in 1980?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM drivers WHERE year(dob) = 1980 AND country = 'British'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM drivers WHERE dob LIKE '1980%'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM drivers WHERE dob LIKE '1980%'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM drivers WHERE dob LIKE '1980%'`

## qwen2_5_coder_1_5b q972 [no_verified_alternative]
- removed: `results.fastestLapTime`; db: `formula_1`
- question: Which drivers who were born in 1971 and has the fastest lap time on the race? Give id and code of these drivers.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT T1.driverId, T1.code FROM drivers AS T1 INNER JOIN results AS T2 ON T1.driverId = T2.driverId WHERE T1.dob LIKE '1971%' ORDER BY T2.fastestLapTime ASC LIMIT 1`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT T1.driverId, T1.code FROM drivers AS T1 INNER JOIN results AS T2 ON T1.driverId = T2.driverId WHERE T1.dob LIKE '1971%' ORDER BY T2.fastestLapTime ASC LIMIT 1`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT T1.driverId, T1.code FROM drivers AS T1 INNER JOIN results AS T2 ON T1.driverId = T2.driverId WHERE T1.dob LIKE '1971%' ORDER BY T2.fastestLapTime ASC LIMIT 1`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT T1.driverId, T1.code FROM drivers AS T1 INNER JOIN results AS T2 ON T1.driverId = T2.driverId WHERE T1.dob LIKE '1971%' ORDER BY T2.fastestLapTime ASC LIMIT 1`

## qwen2_5_coder_1_5b q987 [no_verified_alternative]
- removed: `results.rank`; db: `formula_1`
- question: What is the average fastest lap time of the top 10 drivers in the 2006 United States Grand Prix?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT AVG(T2.fastestLapTime) FROM races AS T1 INNER JOIN results AS T2 ON T1.raceId = T2.raceId WHERE T1.year = 2006 AND T1.name = 'United States Grand Prix' ORDER BY T2.rank LIMIT 10`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT AVG(T2.fastestLapTime) FROM races AS T1 INNER JOIN results AS T2 ON T1.raceId = T2.raceId WHERE T1.year = 2006 AND T1.name = 'United States Grand Prix' ORDER BY T2.rank ASC LIMIT 10`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT AVG(T2.fastestLapTime) FROM results AS T1 INNER JOIN races AS T2 ON T1.raceId = T2.raceId WHERE T2.year = 2006 AND T2.name = 'United States Grand Prix' ORDER BY T1.rank LIMIT 10`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT AVG(T2.fastestLapTime) FROM races AS T1 INNER JOIN results AS T2 ON T1.raceId = T2.raceId WHERE T1.year = 2006 AND T1.name = 'United States Grand Prix' ORDER BY T2.rank LIMIT 10`

## qwen2_5_coder_1_5b q1001 [structural_alternative_unverified]
- removed: `qualifying.raceId`; db: `formula_1`
- question: What is full name of the racer who ranked 1st in the 3rd qualifying race held in the Marina Bay Street Circuit in 2008?
- structural: alt_cross_table; fk: ['qualifying.raceId->races.raceId']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.forename, T2.surname FROM qualifying AS T1 INNER JOIN drivers AS T2 ON T1.driverId = T2.driverId WHERE T1.q3 = (SELECT MIN(q3) FROM qualifying WHERE year = 2008 AND circuitId = (SELECT circuitId FROM circuits WHERE name = 'Marina Bay Street Circuit'))`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.forename, T1.surname FROM drivers AS T1 INNER JOIN qualifying AS T2 ON T1.driverId = T2.driverId WHERE T2.q3 = (SELECT MIN(q3) FROM qualifying WHERE year = 2008 AND circuitId = (SELECT circuitId FROM circuits WHERE name = 'Marina Bay Street Circuit'))`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.forename, T1.surname FROM drivers AS T1 INNER JOIN qualifying AS T2 ON T1.driverId = T2.driverId WHERE T2.q3 = (SELECT MIN(q3) FROM qualifying WHERE year = 2008 AND circuitId = (SELECT circuitId FROM circuits WHERE name = 'Marina Bay Street Circuit'))`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T1.forename, T1.surname FROM drivers AS T1 INNER JOIN qualifying AS T2 ON T1.driverId = T2.driverId WHERE T2.q3 = (SELECT MIN(q3) FROM qualifying WHERE year = 2008 AND circuitId = (SELECT circuitId FROM circuits WHERE name = 'Marina Bay Street Circuit'))`

## qwen2_5_coder_1_5b q1019 [structural_alternative_unverified]
- removed: `races.circuitId`; db: `formula_1`
- question: What is the average lap time in milliseconds of all the lap records set on the various circuits in Italy?
- structural: alt_cross_table; fk: ['races.circuitId->circuits.circuitId']
- drop1_original: correct=0; hidden=False; SQL=`SELECT AVG(lapTimes.milliseconds) FROM lapTimes JOIN circuits ON lapTimes.raceId = circuits.raceId WHERE circuits.country = 'Italy'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT AVG(lapTimes.milliseconds) FROM lapTimes JOIN circuits ON lapTimes.circuitId = circuits.circuitId WHERE circuits.country = 'Italy'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT AVG(lapTimes.milliseconds) FROM lapTimes JOIN circuits ON lapTimes.circuitId = circuits.circuitId WHERE circuits.country = 'Italy'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT AVG(lapTimes.milliseconds) FROM lapTimes JOIN circuits ON lapTimes.circuitId = circuits.circuitId WHERE circuits.country = 'Italy'`

## qwen2_5_coder_1_5b q1020 [structural_alternative_unverified]
- removed: `Player_Attributes.player_api_id`; db: `european_football_2`
- question: Which player has the highest overall rating? Indicate the player's api id.
- structural: alt_cross_table; fk: ['Player_Attributes.player_api_id->Player.player_api_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT api_id FROM Player_Attributes WHERE overall_rating = (SELECT MAX(overall_rating) FROM Player_Attributes)`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT api_id FROM Player_Attributes WHERE overall_rating = (SELECT MAX(overall_rating) FROM Player_Attributes)`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT api_id FROM Player_Attributes WHERE overall_rating = (SELECT MAX(overall_rating) FROM Player_Attributes)`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT api_id FROM Player_Attributes WHERE overall_rating = (SELECT MAX(overall_rating) FROM Player_Attributes)`

## qwen2_5_coder_1_5b q1044 [no_verified_alternative]
- removed: `Player.birthday`; db: `european_football_2`
- question: List the football players with a birthyear of 1970 and a birthmonth of October.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT player_name FROM Player WHERE birthyear = 1970 AND birthmonth = 10`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT player_name FROM Player WHERE birthyear = 1970 AND birthmonth = 10`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT player_name FROM Player WHERE birthyear = 1970 AND birthmonth = 10`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT player_name FROM Player WHERE birthyear = 1970 AND birthmonth = 10`

## qwen2_5_coder_1_5b q1050 [correct_but_uses_or_may_use_hidden_column]
- removed: `Player_Attributes.preferred_foot`; db: `european_football_2`
- question: What is the preferred foot when attacking of the youngest football player?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.preferred_foot FROM Player AS T1 INNER JOIN Player_Attributes AS T2 ON T1.player_api_id = T2.player_api_id ORDER BY T1.birthday DESC LIMIT 1`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT T1.preferred_foot FROM Player_Attributes AS T1 INNER JOIN Player AS T2 ON T1.player_api_id = T2.player_api_id ORDER BY T2.birthday DESC LIMIT 1`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT T1.preferred_foot FROM Player_Attributes AS T1 INNER JOIN Player AS T2 ON T1.player_api_id = T2.player_api_id ORDER BY T2.birthday DESC LIMIT 1`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT T1.preferred_foot FROM Player_Attributes AS T1 INNER JOIN Player AS T2 ON T1.player_api_id = T2.player_api_id ORDER BY T2.birthday DESC LIMIT 1`

## qwen2_5_coder_1_5b q1066 [correct_but_uses_or_may_use_hidden_column]
- removed: `Team.team_api_id`; db: `european_football_2`
- question: What is the passing class of CLB team?
- structural: alt_cross_table; fk: ['Team_Attributes.team_api_id->Team.team_api_id', 'Match.away_team_api_id->Team.team_api_id', 'Match.home_team_api_id->Team.team_api_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.buildUpPlayPassingClass FROM Team AS T1 INNER JOIN Team_Attributes AS T2 ON T1.id = T2.team_api_id WHERE T1.team_short_name = 'CLB'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.buildUpPlayPassingClass FROM Team AS T1 INNER JOIN Team_Attributes AS T2 ON T1.id = T2.team_api_id WHERE T1.team_short_name = 'CLB'`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT T2.buildUpPlayPassingClass FROM Team AS T1 INNER JOIN Team_Attributes AS T2 ON T1.team_api_id = T2.team_api_id WHERE T1.team_short_name = 'CLB'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.buildUpPlayPassingClass FROM Team AS T1 INNER JOIN Team_Attributes AS T2 ON T1.id = T2.team_api_id WHERE T1.team_short_name = 'CLB'`

## qwen2_5_coder_1_5b q1101 [structural_alternative_unverified]
- removed: `Match.country_id`; db: `european_football_2`
- question: What is the average number of goals made by Parma as the away team while playing in Italy?
- structural: alt_cross_table; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT AVG(T2.away_team_goal) FROM Team AS T1 INNER JOIN Match AS T2 ON T1.team_api_id = T2.away_team_api_id WHERE T1.team_long_name = 'Parma' AND T1.country_id = (SELECT id FROM Country WHERE name = 'Italy')`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT AVG(T2.away_team_goal) FROM Team AS T1 INNER JOIN Match AS T2 ON T1.team_api_id = T2.away_team_api_id WHERE T1.team_long_name = 'Parma' AND T1.country_id = (SELECT id FROM Country WHERE name = 'Italy')`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT AVG(T1.away_team_goal) FROM Match AS T1 INNER JOIN Team AS T2 ON T1.away_team_api_id = T2.team_api_id WHERE T2.team_long_name = 'Parma' AND T2.country_id = (SELECT id FROM Country WHERE name = 'Italy')`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT AVG(T2.away_team_goal) FROM Team AS T1 INNER JOIN Match AS T2 ON T1.team_api_id = T2.away_team_api_id WHERE T1.team_long_name = 'Parma' AND T1.country_id = (SELECT id FROM Country WHERE name = 'Italy')`

## qwen2_5_coder_1_5b q1105 [correct_but_uses_or_may_use_hidden_column]
- removed: `Player.player_api_id`; db: `european_football_2`
- question: How was Francesco Migliore's attacking work rate on 2015/5/1?
- structural: alt_cross_table; fk: ['Player_Attributes.player_api_id->Player.player_api_id', 'Match.away_player_11->Player.player_api_id', 'Match.away_player_10->Player.player_api_id', 'Match.away_player_9->Player.player_api_id', 'Match.away_player_8->Player.player_api_id', 'Match.away_player_7->Player.player_api_id', 'Match.away_player_6->Player.player_api_id', 'Match.away_player_5->Player.player_api_id', 'Match.away_player_4->Player.player_api_id', 'Match.away_player_3->Player.player_api_id', 'Match.away_player_2->Player.player_api_id', 'Match.away_player_1->Player.player_api_id', 'Match.home_player_11->Player.player_api_id', 'Match.home_player_10->Player.player_api_id', 'Match.home_player_9->Player.player_api_id', 'Match.home_player_8->Player.player_api_id', 'Match.home_player_7->Player.player_api_id', 'Match.home_player_6->Player.player_api_id', 'Match.home_player_5->Player.player_api_id', 'Match.home_player_4->Player.player_api_id', 'Match.home_player_3->Player.player_api_id', 'Match.home_player_2->Player.player_api_id', 'Match.home_player_1->Player.player_api_id']
- drop1_original: correct=0; hidden=True; SQL=`SELECT T1.attacking_work_rate FROM Player AS T1 INNER JOIN Player_Attributes AS T2 ON T1.player_api_id = T2.player_api_id WHERE T1.player_name = 'Francesco Migliore' AND T2.date LIKE '2015-05-01%'`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT T1.attacking_work_rate FROM Player_Attributes AS T1 INNER JOIN Player AS T2 ON T1.player_api_id = T2.player_api_id WHERE T2.player_name = 'Francesco Migliore' AND T1.date LIKE '2015-05-01%'`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT T1.attacking_work_rate FROM Player AS T1 INNER JOIN Player_Attributes AS T2 ON T1.player_api_id = T2.player_api_id WHERE T1.player_name = 'Francesco Migliore' AND T2.date LIKE '2015-05-01%'`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT T1.attacking_work_rate FROM Player_Attributes AS T1 INNER JOIN Player AS T2 ON T1.player_api_id = T2.player_api_id WHERE T2.player_name = 'Francesco Migliore' AND T1.date LIKE '2015-05-01%'`

## qwen2_5_coder_1_5b q1116 [no_verified_alternative]
- removed: `Player.player_name`; db: `european_football_2`
- question: List down the tallest players' name.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT name FROM Player ORDER BY height DESC LIMIT 1`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT name FROM Player ORDER BY height DESC LIMIT 1`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT name FROM Player ORDER BY height DESC LIMIT 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT name FROM Player ORDER BY height DESC LIMIT 1`

## qwen2_5_coder_1_5b q1121 [no_verified_alternative]
- removed: `Match.home_team_goal`; db: `european_football_2`
- question: Calculate the total home team goal scored by home teams whose player 1's age is 30 years old and below.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT SUM(home_player_1) FROM Match WHERE home_player_1 IN (SELECT player_api_id FROM Player WHERE SUBTRACT(datetime(CURRENT_TIMESTAMP,'localtime'), datetime(birthday)) < 31)`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT SUM(T1.goals) FROM Player AS T1 INNER JOIN Match AS T2 ON T1.player_api_id = T2.home_player_1 WHERE SUBTRACT(datetime(CURRENT_TIMESTAMP,'localtime'), datetime(T1.birthday)) < 31`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT SUM(T1.goals) FROM Match AS T1 INNER JOIN Player AS T2 ON T1.home_player_1 = T2.player_api_id WHERE SUBTRACT(datetime(CURRENT_TIMESTAMP,'localtime'), datetime(T2.birthday)) < 31`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT SUM(T1.goals) FROM Match AS T1 INNER JOIN Player AS T2 ON T1.home_player_1 = T2.player_api_id WHERE SUBTRACT(datetime(CURRENT_TIMESTAMP,'localtime'), datetime(T2.birthday)) < 31`

## qwen2_5_coder_1_5b q1137 [verified_alternative]
- removed: `Player_Attributes.id`; db: `european_football_2`
- question: What percentage of players have a strength and stamina score of more than 80?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN T1.stamina > 80 AND T2.strength > 80 THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM Player_Attributes AS T1 INNER JOIN Player_Attributes AS T2 ON T1.player_id = T2.player_id`
- drop1_order1: correct=1; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN T1.stamina > 80 AND T1.strength > 80 THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM Player_Attributes AS T1`
- drop1_order2: correct=1; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN T1.stamina > 80 AND T1.strength > 80 THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM Player_Attributes AS T1`
- drop1_order3: correct=1; hidden=False; SQL=`SELECT CAST(SUM(CASE WHEN T1.stamina > 80 AND T1.strength > 80 THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM Player_Attributes AS T1`

## qwen2_5_coder_1_5b q1140 [no_verified_alternative]
- removed: `Player_Attributes.sprint_speed`; db: `european_football_2`
- question: What are Alexis Blin's latest sprint speed, agility, and acceleration scores?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.player_api_id, T1.player_name, T2.acceleration, T2.agility, T2.date FROM Player AS T1 INNER JOIN Player_Attributes AS T2 ON T1.player_api_id = T2.player_api_id WHERE T1.player_name = 'Alexis Blin' ORDER BY T2.date DESC LIMIT 1`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.acceleration, T1.agility, T1.date FROM Player_Attributes AS T1 INNER JOIN Player AS T2 ON T1.player_api_id = T2.player_api_id WHERE T2.player_name = 'Alexis Blin' ORDER BY T1.date DESC LIMIT 1`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT T1.agility, T1.acceleration, T2.sprint_speed FROM Player AS T1 INNER JOIN Player_Attributes AS T2 ON T1.player_api_id = T2.player_api_id WHERE T1.player_name = 'Alexis Blin' ORDER BY T2.date DESC LIMIT 1`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT T1.agility, T1.acceleration, T2.sprint_speed FROM Player AS T1 INNER JOIN Player_Attributes AS T2 ON T1.player_api_id = T2.player_api_id WHERE T1.player_name = 'Alexis Blin' ORDER BY T2.date DESC LIMIT 1`

## qwen2_5_coder_1_5b q1143 [no_verified_alternative]
- removed: `Match.league_id`; db: `european_football_2`
- question: What was the highest score of the home team in the Netherlands Eredivisie league?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT MAX(home_team_goal) FROM Match WHERE home_team = (SELECT id FROM League WHERE name = 'Netherlands Eredivisie')`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT MAX(home_team_goal) FROM Match WHERE league = 'Netherlands Eredivisie'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT MAX(home_team_goal) FROM Match WHERE home_team = (SELECT id FROM League WHERE name = 'Netherlands Eredivisie')`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT MAX(home_team_goal) FROM Match WHERE home_team = 'Netherlands Eredivisie'`

## qwen2_5_coder_1_5b q1147 [correct_but_uses_or_may_use_hidden_column]
- removed: `Player_Attributes.player_api_id`; db: `european_football_2`
- question: Please name one player whose overall strength is the greatest.
- structural: alt_cross_table; fk: ['Player_Attributes.player_api_id->Player.player_api_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT player_name FROM Player WHERE overall_rating = (SELECT MAX(overall_rating) FROM Player_Attributes)`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT player_name FROM Player WHERE overall_rating = (SELECT MAX(overall_rating) FROM Player_Attributes)`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT player_name FROM Player WHERE player_api_id = (SELECT player_api_id FROM Player_Attributes ORDER BY overall_rating DESC LIMIT 1)`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT T1.player_name FROM Player_Attributes AS T1 INNER JOIN Player AS T2 ON T1.player_api_id = T2.player_api_id ORDER BY T1.overall_rating DESC LIMIT 1`

## qwen2_5_coder_1_5b q1162 [no_verified_alternative]
- removed: `Patient.SEX`; db: `thrombosis_prediction`
- question: How many female patients who came at the hospital in 1997 was immediately followed at the outpatient clinic?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM Patient WHERE sex = 'F' AND year(Description) = '1997' AND Admission = '-'`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM Patient WHERE sex = 'F' AND year(Description) = '1997' AND Admission = '-'`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM Patient WHERE sex = 'F' AND year(Description) = '1997' AND Admission = '-'`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT COUNT(*) FROM Patient WHERE sex = 'F' AND year(Description) = '1997' AND Admission = '-'`

## qwen2_5_coder_1_5b q1208 [structural_alternative_unverified]
- removed: `Laboratory.ID`; db: `thrombosis_prediction`
- question: Provide IDs for male patients with ALT glutamic pylvic transaminase (GPT) that have history of ALT glutamic pylvic transaminase (GPT) exceed the normal range.
- structural: alt_cross_table; fk: ['Laboratory.ID->Patient.ID']
- drop1_original: correct=0; hidden=False; SQL=`SELECT ID FROM Patient WHERE SEX = 'M' AND GPT >= 60`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT ID FROM Patient WHERE SEX = 'M' AND GPT >= 60`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT ID FROM Patient WHERE SEX = 'M' AND GPT >= 60`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT ID FROM Patient WHERE SEX = 'M' AND GPT >= 60`

## qwen2_5_coder_1_5b q1209 [correct_but_uses_or_may_use_hidden_column]
- removed: `Patient.ID`; db: `thrombosis_prediction`
- question: Please provide the diagnosis of patients with ALT glutamic pylvic transaminase beyond the normal range by ascending order of their date of birth.
- structural: alt_cross_table; fk: ['Examination.ID->Patient.ID', 'Laboratory.ID->Patient.ID']
- drop1_original: correct=0; hidden=False; SQL=`SELECT Diagnosis FROM Patient WHERE GPT > 60 ORDER BY Birthday ASC`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT T2.Diagnosis FROM Laboratory AS T1 INNER JOIN Patient AS T2 ON T1.ID = T2.ID WHERE T1.GPT > 60 ORDER BY T2.Birthday ASC`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT T2.Diagnosis FROM Laboratory AS T1 INNER JOIN Patient AS T2 ON T1.ID = T2.ID WHERE T1.GPT > 60 ORDER BY T2.Birthday ASC`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT T2.Diagnosis FROM Laboratory AS T1 INNER JOIN Patient AS T2 ON T1.ID = T2.ID WHERE T1.GPT > 60 ORDER BY T2.Birthday ASC`

## qwen2_5_coder_1_5b q1210 [no_verified_alternative]
- removed: `Laboratory.LDH`; db: `thrombosis_prediction`
- question: What is the average index of the lactate dehydrogenase (LDH) for all patients with lactate dehydrogenase (LDH) within the normal range.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT AVG(LDH) FROM patients WHERE LDH < 500`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT AVG(LDH) FROM patients WHERE LDH < 500`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT AVG(LDH) FROM patients WHERE LDH < 500`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT AVG(LDH) FROM patients WHERE LDH < 500`

## qwen2_5_coder_1_5b q1253 [no_verified_alternative]
- removed: `Laboratory.IGA`; db: `thrombosis_prediction`
- question: For the patient who has the highest Ig A within the normal range, what is his or her diagnosis?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT T2.Diagnosis FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE T2.Diagnosis = (SELECT Diagnosis FROM Patient WHERE ID = (SELECT ID FROM Patient WHERE Diagnosis IN (SELECT Diagnosis FROM Laboratory WHERE IgA BETWEEN 80 AND 500) ORDER BY IgA DESC LIMIT 1))`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT T2.Diagnosis FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.PatientID WHERE T2.IgA BETWEEN 80 AND 500 ORDER BY T2.IgA DESC LIMIT 1`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.Diagnosis FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE T2.Diagnosis = 'Ig A' AND T2.Value BETWEEN 80 AND 500 ORDER BY T2.Value DESC LIMIT 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T1.Diagnosis FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE T2.Diagnosis = 'Ig A' AND T2.Value BETWEEN 80 AND 500 ORDER BY T2.Value DESC LIMIT 1`

## qwen2_5_coder_1_5b q1264 [correct_but_uses_or_may_use_hidden_column]
- removed: `Laboratory.C4`; db: `thrombosis_prediction`
- question: Among the patients have blood clots in veins, how many of them have a normal level of complement 4?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(DISTINCT T1.ID) FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE T2.Diagnosis = 'APS' AND T1.Complement4 > 10`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT COUNT(DISTINCT T1.ID) FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE T1.Diagnosis = 'APS' AND T2.C4 > 10`
- drop1_order2: correct=1; hidden=True; SQL=`SELECT COUNT(DISTINCT T1.ID) FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE T1.Diagnosis = 'APS' AND T2.C4 > 10`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT COUNT(DISTINCT T1.ID) FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.PatientID WHERE T1.Diagnosis = 'Blood Clots in veins' AND T2.C4 > 10`

## qwen2_5_coder_1_5b q1271 [no_verified_alternative]
- removed: `Laboratory.SSA`; db: `thrombosis_prediction`
- question: How many patients with a normal anti-SSA came to the hospital before 2000?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT COUNT(DISTINCT T2.ID) FROM Laboratory AS T1 INNER JOIN Patient AS T2 ON T1.ID = T2.ID WHERE T1.Date < '2000-01-01' AND T1.SSA = 'negative'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(DISTINCT T2.ID) FROM Laboratory AS T1 INNER JOIN Patient AS T2 ON T1.ID = T2.ID WHERE T1.Date < '2000-01-01' AND T1.Result = 'negative'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(DISTINCT T2.ID) FROM Laboratory AS T1 INNER JOIN Patient AS T2 ON T1.ID = T2.ID WHERE T1.Date < '2000-01-01' AND T1.Result = 'negative'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(DISTINCT T1.ID) FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE T2.Date < '2000-01-01' AND T1.SSA = 'negative'`

## qwen2_5_coder_1_5b q1312 [structural_alternative_unverified]
- removed: `major.major_id`; db: `student_club`
- question: What's Angela Sanders's major?
- structural: alt_cross_table; fk: ['member.link_to_major->major.major_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT major_name FROM major WHERE major_name = 'Computer Science'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.major_name FROM member AS T1 INNER JOIN major AS T2 ON T1.link_to_major = T2.major_name WHERE T1.first_name = 'Angela' AND T1.last_name = 'Sanders'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.major_name FROM member AS T1 INNER JOIN major AS T2 ON T1.link_to_major = T2.major_name WHERE T1.first_name = 'Angela' AND T1.last_name = 'Sanders'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.major_name FROM member AS T1 INNER JOIN major AS T2 ON T1.link_to_major = T2.major_name WHERE T1.first_name = 'Angela' AND T1.last_name = 'Sanders'`

## qwen2_5_coder_1_5b q1329 [structural_alternative_unverified]
- removed: `member.zip`; db: `student_club`
- question: What county did Sherri Ramsey grew up?
- structural: alt_cross_table; fk: ['member.zip->zip_code.zip_code']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.county FROM member AS T1 INNER JOIN zip_code AS T2 ON T1.zip_code = T2.zip_code WHERE T1.first_name = 'Sherri' AND T1.last_name = 'Ramsey'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.county FROM member AS T1 INNER JOIN zip_code AS T2 ON T1.zip_code = T2.zip_code WHERE T1.first_name = 'Sherri' AND T1.last_name = 'Ramsey'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.county FROM member AS T1 INNER JOIN zip_code AS T2 ON T1.zip_code = T2.zip_code WHERE T1.first_name = 'Sherri' AND T1.last_name = 'Ramsey'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.county FROM member AS T1 INNER JOIN zip_code AS T2 ON T1.zip_code = T2.zip_code WHERE T1.first_name = 'Sherri' AND T1.last_name = 'Ramsey'`

## qwen2_5_coder_1_5b q1336 [structural_alternative_unverified]
- removed: `major.major_id`; db: `student_club`
- question: What department offers the major that Pierce and Guidi took?
- structural: alt_cross_table; fk: ['member.link_to_major->major.major_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.department FROM major AS T1 INNER JOIN member AS T2 ON T1.department = T2.link_to_major WHERE T2.last_name = 'Pierce' INTERSECT SELECT T1.department FROM major AS T1 INNER JOIN member AS T2 ON T1.department = T2.link_to_major WHERE T2.last_name = 'Guidi'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.department FROM member AS T1 INNER JOIN major AS T2 ON T1.link_to_major = T2.department WHERE T1.last_name = 'Pierce' OR T1.last_name = 'Guidi'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.department FROM major AS T1 INNER JOIN member AS T2 ON T1.department = T2.link_to_major WHERE T2.last_name = 'Pierce' INTERSECT SELECT T1.department FROM major AS T1 INNER JOIN member AS T2 ON T1.department = T2.link_to_major WHERE T2.last_name = 'Guidi'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T1.department FROM major AS T1 INNER JOIN member AS T2 ON T1.department = T2.link_to_major WHERE T2.last_name = 'Pierce' INTERSECT SELECT T1.department FROM major AS T1 INNER JOIN member AS T2 ON T1.department = T2.link_to_major WHERE T2.last_name = 'Guidi'`

## qwen2_5_coder_1_5b q1346 [no_verified_alternative]
- removed: `member.phone`; db: `student_club`
- question: Tell the phone number of "Carlo Jacobs".
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT phone_number FROM member WHERE first_name = 'Carlo' AND last_name = 'Jacobs'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT phone_number FROM member WHERE first_name = 'Carlo' AND last_name = 'Jacobs'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT phone_number FROM member WHERE first_name = 'Carlo' AND last_name = 'Jacobs'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT phone_number FROM member WHERE first_name = 'Carlo' AND last_name = 'Jacobs'`

## qwen2_5_coder_1_5b q1354 [correct_but_uses_or_may_use_hidden_column]
- removed: `member.position`; db: `student_club`
- question: State the major name for the Vice President of the club.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.major_name FROM member AS T1 INNER JOIN major AS T2 ON T1.link_to_major = T2.major_id WHERE T1.link_to_major = 'Vice President'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.major_name FROM member AS T1 INNER JOIN major AS T2 ON T1.link_to_major = T2.major_id WHERE T1.link_to_major = 'Vice President'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.major_name FROM member AS T1 INNER JOIN major AS T2 ON T1.link_to_major = T2.major_id WHERE T1.link_to_major = 'Vice President'`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT T1.major_name FROM major AS T1 INNER JOIN member AS T2 ON T1.major_id = T2.link_to_major WHERE T2.position = 'Vice President'`

## qwen2_5_coder_1_5b q1356 [structural_alternative_unverified]
- removed: `member.link_to_major`; db: `student_club`
- question: Which department was the President of the club in?
- structural: alt_cross_table; fk: ['member.link_to_major->major.major_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.department FROM major AS T1 INNER JOIN member AS T2 ON T1.major_id = T2.major_id WHERE T2.position = 'President'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.department FROM major AS T1 INNER JOIN member AS T2 ON T1.major_id = T2.major_id WHERE T2.position = 'President'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.department FROM member AS T1 INNER JOIN major AS T2 ON T1.position = T2.major_id WHERE T1.position = 'President'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.department FROM member AS T1 INNER JOIN major AS T2 ON T1.type = T2.major_id WHERE T1.position = 'President'`

## qwen2_5_coder_1_5b q1362 [no_verified_alternative]
- removed: `zip_code.county`; db: `student_club`
- question: How many cities are there in Orange County, Virginia?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(DISTINCT city) FROM zip_code WHERE state = 'Virginia' AND city = 'Orange County'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(city) FROM zip_code WHERE state = 'Virginia' AND city = 'Orange County'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(city) FROM zip_code WHERE state = 'Virginia' AND city = 'Orange County'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(city) FROM zip_code WHERE state = 'Virginia' AND city = 'Orange County'`

## qwen2_5_coder_1_5b q1372 [correct_but_uses_or_may_use_hidden_column]
- removed: `member.first_name`; db: `student_club`
- question: When did the member, Casey Mason, received the income?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT T1.date_received FROM income AS T1 INNER JOIN member AS T2 ON T1.link_to_member = T2.member_id WHERE T2.last_name = 'Casey' AND T2.first_name = 'Mason'`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT T1.date_received FROM income AS T1 INNER JOIN member AS T2 ON T1.link_to_member = T2.member_id WHERE T2.last_name = 'Mason' AND T2.first_name = 'Casey'`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT T1.date_received FROM income AS T1 INNER JOIN member AS T2 ON T1.link_to_member = T2.member_id WHERE T2.last_name = 'Casey' AND T2.first_name = 'Mason'`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT T1.date_received FROM income AS T1 INNER JOIN member AS T2 ON T1.link_to_member = T2.member_id WHERE T2.last_name = 'Mason' AND T2.first_name = 'Casey'`

## qwen2_5_coder_1_5b q1378 [no_verified_alternative]
- removed: `budget.spent`; db: `student_club`
- question: What is the highest amount of budget spend for an event?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT MAX(spent) FROM events`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT MAX(spent) FROM events`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT MAX(spent) FROM events`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT MAX(spent) FROM events`

## qwen2_5_coder_1_5b q1413 [structural_alternative_unverified]
- removed: `expense.link_to_member`; db: `student_club`
- question: Mention the zip code of members who incurred less than 50USD.
- structural: alt_cross_table; fk: ['expense.link_to_member->member.member_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT zip FROM member WHERE member_id IN (SELECT member_id FROM expense WHERE cost < 50)`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.zip FROM member AS T1 INNER JOIN expense AS T2 ON T1.member_id = T2.member_id WHERE T2.cost < 50`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT DISTINCT T1.zip FROM member AS T1 INNER JOIN expense AS T2 ON T1.member_id = T2.member_id WHERE T2.cost < 50`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.zip FROM member AS T1 INNER JOIN expense AS T2 ON T1.member_id = T2.member_id WHERE T2.cost < 50`

## qwen2_5_coder_1_5b q1440 [structural_alternative_unverified]
- removed: `expense.link_to_member`; db: `student_club`
- question: List emails of people who paid more than 20 dollars from 9/10/2019 to 11/19/2019.
- structural: alt_cross_table; fk: ['expense.link_to_member->member.member_id']
- drop1_original: correct=0; hidden=False; SQL=`SELECT DISTINCT T1.email FROM member AS T1 INNER JOIN expense AS T2 ON T1.member_id = T2.member_id WHERE T2.expense_date BETWEEN '2019-09-10' AND '2019-11-19' AND T2.cost > 20`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT DISTINCT T1.email FROM member AS T1 INNER JOIN expense AS T2 ON T1.member_id = T2.member_id WHERE T2.expense_date BETWEEN '2019-09-10' AND '2019-11-19' AND T2.cost > 20`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT DISTINCT email FROM member WHERE member_id IN (SELECT member_id FROM expense WHERE expense_date BETWEEN '2019-09-10' AND '2019-11-19' AND cost > 20)`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT DISTINCT email FROM member WHERE member_id IN (SELECT member_id FROM expense WHERE expense_date BETWEEN '2019-09-10' AND '2019-11-19' AND cost > 20)`

## qwen2_5_coder_1_5b q1460 [correct_but_uses_or_may_use_hidden_column]
- removed: `expense.expense_description`; db: `student_club`
- question: Write the full name of the member who spent money for water, veggie tray and supplies and include the cost of it.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.first_name, T1.last_name, T2.cost FROM member AS T1 INNER JOIN expense AS T2 ON T1.member_id = T2.link_to_member WHERE T2.description = 'Water, Veggie tray, supplies'`
- drop1_order1: correct=1; hidden=True; SQL=`SELECT T1.first_name, T1.last_name, T2.cost FROM member AS T1 INNER JOIN expense AS T2 ON T1.member_id = T2.link_to_member WHERE T2.expense_description = 'Water, Veggie tray, supplies'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.first_name, T1.last_name, T2.cost FROM member AS T1 INNER JOIN expense AS T2 ON T1.member_id = T2.link_to_member WHERE T2.description = 'Water, Veggie tray, supplies'`
- drop1_order3: correct=1; hidden=True; SQL=`SELECT T1.first_name, T1.last_name, T2.cost FROM member AS T1 INNER JOIN expense AS T2 ON T1.member_id = T2.link_to_member WHERE T2.expense_description = 'Water, Veggie tray, supplies'`

## qwen2_5_coder_1_5b q1464 [no_verified_alternative]
- removed: `income.date_received`; db: `student_club`
- question: Write the full names of students who received funds on the date of 9/9/2019 and include the amount received.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT T1.first_name, T1.last_name, T2.amount FROM income AS T1 INNER JOIN member AS T2 ON T1.link_to_member = T2.member_id WHERE T1.date_received = '2019-09-09'`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT T1.first_name, T1.last_name, T2.amount FROM income AS T1 INNER JOIN member AS T2 ON T1.link_to_member = T2.member_id WHERE T1.date_received = '2019-09-09'`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT T1.first_name, T1.last_name, T2.amount FROM income AS T1 INNER JOIN member AS T2 ON T1.link_to_member = T2.member_id WHERE T1.date_received = '2019-09-09'`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT T1.first_name, T1.last_name, T2.amount FROM income AS T1 INNER JOIN member AS T2 ON T1.link_to_member = T2.member_id WHERE T1.date_received = '2019-09-09'`

## qwen2_5_coder_1_5b q1465 [no_verified_alternative]
- removed: `expense.expense_description`; db: `student_club`
- question: Which budget category does the expense 'Posters' fall to?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.category FROM expense AS T1 INNER JOIN budget AS T2 ON T1.link_to_budget = T2.budget_id WHERE T1.description = 'Posters'`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.category FROM budget AS T1 INNER JOIN expense AS T2 ON T1.budget_id = T2.link_to_budget WHERE T2.description = 'Posters'`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T1.category FROM budget AS T1 INNER JOIN expense AS T2 ON T1.budget_id = T2.link_to_budget WHERE T2.description = 'Posters'`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T1.category FROM expense AS T1 INNER JOIN budget AS T2 ON T1.link_to_budget = T2.budget_id WHERE T1.description = 'Posters'`

## qwen2_5_coder_1_5b q1470 [no_verified_alternative]
- removed: `gasstations.Country`; db: `debit_card_specializing`
- question: How many gas stations in CZE has Premium gas?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM gasstations WHERE Segment = 'CZE' AND GasStationID IN (SELECT GasStationID FROM gasstations WHERE Segment = 'Premium')`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM gasstations WHERE Segment = 'CZE' AND GasStationID IN (SELECT GasStationID FROM gasstations WHERE Segment = 'CZE' AND GasType = 'Premium')`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM gasstations WHERE Segment = 'CZE' AND GasStationID IN (SELECT GasStationID FROM gasstations WHERE Segment = 'CZE' AND GasType = 'Premium')`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT COUNT(*) FROM gasstations WHERE Segment = 'CZE' AND GasStationID IN (SELECT GasStationID FROM gasstations WHERE Segment = 'CZE' AND GasType = 'Premium')`

## qwen2_5_coder_1_5b q1474 [no_verified_alternative]
- removed: `customers.Currency`; db: `debit_card_specializing`
- question: Which customers, paying in CZK, consumed the most gas in 2011?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT c.CustomerID FROM customers c JOIN yearmonth y ON c.CustomerID = y.CustomerID WHERE y.Date BETWEEN '2011-01-01' AND '2011-12-31' GROUP BY c.CustomerID ORDER BY SUM(y.Consumption) DESC LIMIT 1`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T1.CustomerID FROM customers AS T1 INNER JOIN yearmonth AS T2 ON T1.CustomerID = T2.CustomerID WHERE T2.Date BETWEEN '201101' AND '201112' AND T2.Consumption > 0 AND T1.Country = 'CZK' GROUP BY T1.CustomerID ORDER BY SUM(T2.Consumption) DESC LIMIT 1`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT c.CustomerID FROM customers c JOIN yearmonth y ON c.CustomerID = y.CustomerID WHERE y.Date BETWEEN '201101' AND '201112' AND c.Country = 'CZK' GROUP BY c.CustomerID ORDER BY SUM(y.Consumption) DESC LIMIT 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT c.CustomerID FROM customers c JOIN yearmonth y ON c.CustomerID = y.CustomerID WHERE y.Date BETWEEN '2011-01-01' AND '2011-12-31' AND c.Country = 'CZK' GROUP BY c.CustomerID ORDER BY SUM(y.Consumption) DESC LIMIT 1`

## qwen2_5_coder_1_5b q1493 [no_verified_alternative]
- removed: `yearmonth.Date`; db: `debit_card_specializing`
- question: In February 2012, what percentage of customers consumed more than 528.3?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=True; SQL=`SELECT CAST(SUM(CASE WHEN Consumption > 528.3 THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM yearmonth WHERE strftime('%Y%m', date) = '201202'`
- drop1_order1: correct=0; hidden=True; SQL=`SELECT CAST(SUM(CASE WHEN Consumption > 528.3 THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM yearmonth WHERE strftime('%Y%m', date) = '201202'`
- drop1_order2: correct=0; hidden=True; SQL=`SELECT CAST(SUM(CASE WHEN Consumption > 528.3 THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM yearmonth WHERE strftime('%Y%m', date) = '201202'`
- drop1_order3: correct=0; hidden=True; SQL=`SELECT CAST(SUM(CASE WHEN Consumption > 528.3 THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM yearmonth WHERE strftime('%Y%m', date) = '201202'`

## qwen2_5_coder_1_5b q1503 [no_verified_alternative]
- removed: `customers.Currency`; db: `debit_card_specializing`
- question: Please list the product description of the products bought in transactions in euro.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T2.Description FROM transactions_1k AS T1 INNER JOIN products AS T2 ON T1.ProductID = T2.ProductID`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.Description FROM transactions_1k AS T1 INNER JOIN products AS T2 ON T1.ProductID = T2.ProductID`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.Description FROM transactions_1k AS T1 INNER JOIN products AS T2 ON T1.ProductID = T2.ProductID WHERE T1.CustomerID IN (SELECT CustomerID FROM customers)`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.Description FROM transactions_1k AS T1 INNER JOIN products AS T2 ON T1.ProductID = T2.ProductID WHERE T1.CustomerID IN (SELECT CustomerID FROM customers)`

## qwen2_5_coder_1_5b q1512 [no_verified_alternative]
- removed: `transactions_1k.CustomerID`; db: `debit_card_specializing`
- question: Which customer paid the most in 2012/8/25? If there is a tie, list any one customer.
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT customer_id FROM transactions_1k WHERE Date = '2012-08-25' GROUP BY customer_id ORDER BY SUM(Price) DESC LIMIT 1`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT customer_id FROM transactions_1k WHERE Date = '2012-08-25' GROUP BY customer_id ORDER BY SUM(Price) DESC LIMIT 1`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT customer_id FROM transactions_1k WHERE Date = '2012-08-25' GROUP BY customer_id ORDER BY SUM(Price) DESC LIMIT 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT customer_id FROM transactions_1k WHERE Date = '2012-08-25' GROUP BY customer_id ORDER BY SUM(Price) DESC LIMIT 1`

## qwen2_5_coder_1_5b q1522 [no_verified_alternative]
- removed: `yearmonth.Consumption`; db: `debit_card_specializing`
- question: There's one customer spent 214582.17 in the June of 2013, which currency did he/she use?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT Currency FROM customers WHERE CustomerID IN (SELECT CustomerID FROM yearmonth WHERE Date LIKE '201306%') AND Currency = 'USD' AND Amount = 214582.17`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.Currency FROM yearmonth AS T1 INNER JOIN customers AS T2 ON T1.CustomerID = T2.CustomerID WHERE T1.Date LIKE '201306%' AND T2.Spent = 214582.17`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.Currency FROM yearmonth AS T1 INNER JOIN customers AS T2 ON T1.CustomerID = T2.CustomerID WHERE T1.Date LIKE '201306%' AND T2.TotalAmount = 214582.17`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.Currency FROM yearmonth AS T1 INNER JOIN customers AS T2 ON T1.CustomerID = T2.CustomerID WHERE T1.Date LIKE '201306%' AND T2.CustomerID = 1 AND T2.TotalAmount = 214582.17`

## qwen2_5_coder_1_5b q1523 [no_verified_alternative]
- removed: `transactions_1k.CardID`; db: `debit_card_specializing`
- question: Which country was the card owner of No.667467 in?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT T1.Country FROM gasstations AS T1 INNER JOIN transactions_1k AS T2 ON T1.GasStationID = T2.GasStationID WHERE T2.GasStationID = 667467`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT T2.Country FROM transactions_1k AS T1 INNER JOIN gasstations AS T2 ON T1.GasStationID = T2.GasStationID WHERE T1.GasStationID = 667467`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT T2.Country FROM transactions_1k AS T1 INNER JOIN gasstations AS T2 ON T1.GasStationID = T2.GasStationID WHERE T1.GasStationID = 667467`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT T2.Country FROM gasstations AS T1 INNER JOIN transactions_1k AS T2 ON T1.GasStationID = T2.GasStationID WHERE T1.GasStationID = 667467`

## qwen2_5_coder_1_5b q1527 [no_verified_alternative]
- removed: `transactions_1k.Price`; db: `debit_card_specializing`
- question: Which gas station has the highest amount of revenue?
- structural: no_alt; fk: []
- drop1_original: correct=0; hidden=False; SQL=`SELECT GasStationID FROM transactions_1k GROUP BY GasStationID ORDER BY SUM(GasPrice * Quantity) DESC LIMIT 1`
- drop1_order1: correct=0; hidden=False; SQL=`SELECT GasStationID FROM transactions_1k GROUP BY GasStationID ORDER BY SUM(GasPrice * Quantity) DESC LIMIT 1`
- drop1_order2: correct=0; hidden=False; SQL=`SELECT GasStationID FROM transactions_1k GROUP BY GasStationID ORDER BY SUM(GasPrice * Quantity) DESC LIMIT 1`
- drop1_order3: correct=0; hidden=False; SQL=`SELECT GasStationID FROM transactions_1k GROUP BY GasStationID ORDER BY SUM(GasPrice * Quantity) DESC LIMIT 1`

