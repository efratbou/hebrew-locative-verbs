<div dir="rtl" lang="he">

# חומר משלים לפרק 5

קובץ זה משלים את [פרק 5](SECTION_5.md). הוא כולל פרטי שיטה, טבלאות ואיורים שאינם נחוצים לטיעון המרכזי, את טבלת העקיבות של כל המספרים בפרק ובקובץ זה, והוראות שחזור. המונחים ותוויות המעמד הם אלה של הפרק.

יחידת הסיווג היא **מפתח** (ההגדרה בסעיף 5.2 בפרק). מפתח של ערך יחיד נכתב כשורש ובניין, למשל `שים.S` (השורש שי"ם בבניין הקל; S – קל ונפעל, I – פיעל, פועל והתפעל, C – הפעיל והופעל). מפתח משולב (`X|Z`) מחזיק כמה ערכים, והסימן `~` מציין שותף דו-משמעי שאינו ערך בלקסיקון.

## נ1 פרטי שיטה

**הלקסיקון.** המאמר מונה 95<!--p:13--> פועלי A, אך רשימתו כוללת 96 פעלים. הלקסיקון כולל את כל 96, והפער מתועד בקובץ הלקסיקון (`config/locative_verbs.yaml`). לכמה ערכים נוספה הגבלה לפי משמעות, שנקבעה בשלב הפיתוח.

**חילוץ המשלימים.** המושא הישיר כולל מושא עם "את" או בלעדיו, כינוי מושא חבור, כינוי נפרד (כמו "אותו"), ובפועל סביל – את הנושא. משפחת מן כוללת את מ- ואת כל צירוף של מ- עם מילת יחס נוספת (בהיקש מהערה 22 במאמר), ומשפחת ב- כוללת את "בתוך". מופעים שמבנם נקבע בכלל ה"מן" החלקי או בכלל השם הסתמי אינם משתתפים במבחן הזהות, משום שאין בהם צירוף יחס בתפקיד הנבדק.

**שלוש גרסאות של קביעת התפקידים.** לצד הגרסה הפשוטה (R0) נבנו שתי גרסאות מורכבות יותר, שמוסיפות אומדן של "מקומיות" לשמות שאינם ברשימת סוגי השמות ופענוח של כינויי גוף. לפי הכלל שנקבע מראש, הגרסה הפשוטה גוברת, אלא אם גרסה מורכבת עדיפה עליה ביותר מנקודת F1 אחת ובאופן מובהק במבחן McNemar. על חלק התיקוף, ה-macro-F1 המאוחד של R0 היה 0.307<!--e:g5.pooled.R0-->; של R1 הוא היה 0.333<!--e:g5.pooled.R1-->, ושל R2 הוא היה 0.325<!--e:g5.pooled.R2-->. ההפרש בין R1 ל-R0 לא היה מובהק (p = 1.0<!--e:g5.mcnemar_p-->), ולכן נבחרה הגרסה R0<!--e:g5.chosen-->, שבה משתמש כל הפרק.

**מדגמי ההערכה.** התיוג נעשה בשני מעברים נפרדים של אותו מודל, עם הכרעה דטרמיניסטית ביניהם ובקרת איכות, והתוויות הוקפאו לפני כל שימוש. חלק הבדיקה נקרא פעם אחת לכל מאגר, לאחר בחירת הגרסה, ומופעים שנחשפו קודם לכן הוצאו ממנו.

## נ2 טבלאות ואיורים נוספים

### קביעת המבנה במופעים

**טבלה נ1.** תוצאות קביעת המבנה, כאחוז מן המופעים בכל מאגר. מעמד: ראשי.

| | מקרא | חז"ל | ימי הביניים | השכלה | עברית מודרנית |
|---|---|---|---|---|---|
| מבנה A | 15.6%<!--e:out.A.mikra.share--> | 11.4%<!--e:out.A.hazal.share--> | 10.0%<!--e:out.A.medieval.share--> | 12.7%<!--e:out.A.haskala.share--> | 16.4%<!--e:out.A.modern.share--> |
| מבנה B | 8.9%<!--e:out.B.mikra.share--> | 5.8%<!--e:out.B.hazal.share--> | 5.1%<!--e:out.B.medieval.share--> | 8.3%<!--e:out.B.haskala.share--> | 6.0%<!--e:out.B.modern.share--> |
| דו-משמעי | 2.6%<!--e:out.AMBIGUOUS.mikra.share--> | 1.7%<!--e:out.AMBIGUOUS.hazal.share--> | 2.0%<!--e:out.AMBIGUOUS.medieval.share--> | 2.7%<!--e:out.AMBIGUOUS.haskala.share--> | 1.6%<!--e:out.AMBIGUOUS.modern.share--> |
| לא לוקטיבי | 3.9%<!--e:out.NON_LOCATIVE.mikra.share--> | 2.2%<!--e:out.NON_LOCATIVE.hazal.share--> | 2.5%<!--e:out.NON_LOCATIVE.medieval.share--> | 3.5%<!--e:out.NON_LOCATIVE.haskala.share--> | 6.7%<!--e:out.NON_LOCATIVE.modern.share--> |
| מבנה לא נקבע | 69.0%<!--e:out.UNDETERMINED.mikra.share--> | 78.9%<!--e:out.UNDETERMINED.hazal.share--> | 80.4%<!--e:out.UNDETERMINED.medieval.share--> | 72.9%<!--e:out.UNDETERMINED.haskala.share--> | 69.4%<!--e:out.UNDETERMINED.modern.share--> |

![קביעת המבנה במופעים, לפי מאגר](../results/loc/section5_figures/f1_outcomes.png)

**איור נ1.** התפלגות תוצאות קביעת המבנה בכל מאגר (n ליד כל עמודה). אלה תוצאות של המערכת ולא שכיחויות לשוניות: "מבנה לא נקבע" פירושו שלא נמצאה ראיה מספקת, ולא שהמופע אינו לוקטיבי. מעמד: ראשי.

**מדוע לא נקבע מבנה.** במקרא, מבין המופעים שמבנם לא נקבע, ב-2,620<!--e:undet.mikra.no_object--> לא נמצא מושא ישיר, ב-2,264<!--e:undet.mikra.no_arguments--> לא נמצא אף משלים, ב-2,018<!--e:undet.mikra.do_only_untyped--> נמצא רק מושא ישיר שסוגו אינו ידוע, וב-1,272<!--e:undet.mikra.animate_or_unclear_pair--> שני המשלימים הם יצורים חיים או שמות שסוגם לא ברור. בעברית המודרנית המספרים המקבילים הם 451,460<!--e:undet.modern.no_object-->, 265,437<!--e:undet.modern.no_arguments-->, 399,370<!--e:undet.modern.do_only_untyped--> ו-316,781<!--e:undet.modern.animate_or_unclear_pair-->.

**רווחי סמך.** רווחי הסמך של השיעורים צרים מאוד בגלל גודל המאגרים; למשל, שיעור המופעים שמבנם לא נקבע בעברית המודרנית הוא 69.3%–69.4%<!--e:out.UNDETERMINED.modern.ci95--> ברווח סמך של 95%. רווח כזה משקף רק את שונות הדגימה, ואינו כולל את השגיאה השיטתית של המערכת, שהיא מקור אי-הוודאות העיקרי.

### מחלקות המפתחות

**טבלה נ2.** מחלקות המפתחות (k = 1) והשוואה לסיווג המאמר. מעמד: ראשי; שתי השורות האחרונות – רגישות.

| | מקרא | חז"ל | ימי הביניים | השכלה | עברית מודרנית |
|---|---|---|---|---|---|
| דו-משמעי | 5<!--e:cls.AMBIGUOUS.mikra.n--> | 10<!--e:cls.AMBIGUOUS.hazal.n--> | 8<!--e:cls.AMBIGUOUS.medieval.n--> | 9<!--e:cls.AMBIGUOUS.haskala.n--> | 13<!--e:cls.AMBIGUOUS.modern.n--> |
| לא לוקטיבי | 7<!--e:cls.NON_LOCATIVE.mikra.n--> | 22<!--e:cls.NON_LOCATIVE.hazal.n--> | 14<!--e:cls.NON_LOCATIVE.medieval.n--> | 19<!--e:cls.NON_LOCATIVE.haskala.n--> | 29<!--e:cls.NON_LOCATIVE.modern.n--> |
| מפתחות שאפשר להשוות למאמר | 346<!--e:conf.mikra.comparable--> | 622<!--e:conf.hazal.comparable--> | 522<!--e:conf.medieval.comparable--> | 656<!--e:conf.haskala.comparable--> | 962<!--e:conf.modern.comparable--> |
| מפתחות שמחלקתם משתנה ב-k = 2 | 100<!--e:sens.keys_class_changes_at_k2.mikra.n--> | 142<!--e:sens.keys_class_changes_at_k2.hazal.n--> | 135<!--e:sens.keys_class_changes_at_k2.medieval.n--> | 165<!--e:sens.keys_class_changes_at_k2.haskala.n--> | 269<!--e:sens.keys_class_changes_at_k2.modern.n--> |
| מפתחות שמחלקתם משתנה ב-k = 3 | 138<!--e:sens.keys_class_changes_at_k3.mikra.n--> | 193<!--e:sens.keys_class_changes_at_k3.hazal.n--> | 170<!--e:sens.keys_class_changes_at_k3.medieval.n--> | 218<!--e:sens.keys_class_changes_at_k3.haskala.n--> | 375<!--e:sens.keys_class_changes_at_k3.modern.n--> |

שאר המחלקות מופיעות בטבלה 5.2 בפרק.

![סיווג המפתחות והתאמתו לסיווג המאמר](../results/loc/section5_figures/f2_classes.png)

**איור נ2.** מחלקות המפתחות בכל מאגר (שמאל), ושיעור המפתחות שמחלקתם זהה לסיווג המאמר מתוך אלה שאפשר להשוות (ימין). המפתחות כוללים מפתחות משולבים. מעמד: ראשי.

### מבחן הזהות: פירוט

**טבלה נ3.** פירוט נוסף של מבחן הזהות במפתחות שסווגו A/B (m = 1). מעמד: ראשי.

| | מקרא | חז"ל | ימי הביניים | השכלה | עברית מודרנית |
|---|---|---|---|---|---|
| "על" כ-ב-: זהות מתועדת | 41<!--e:id.al_as_b_IDENTITY_ATTESTED.mikra.n--> | 105<!--e:id.al_as_b_IDENTITY_ATTESTED.hazal.n--> | 86<!--e:id.al_as_b_IDENTITY_ATTESTED.medieval.n--> | 134<!--e:id.al_as_b_IDENTITY_ATTESTED.haskala.n--> | 221<!--e:id.al_as_b_IDENTITY_ATTESTED.modern.n--> |
| "על" כ-ב-: דוגמה נגדית | 20<!--e:id.al_as_b_COUNTEREXAMPLE.mikra.n--> | 23<!--e:id.al_as_b_COUNTEREXAMPLE.hazal.n--> | 20<!--e:id.al_as_b_COUNTEREXAMPLE.medieval.n--> | 30<!--e:id.al_as_b_COUNTEREXAMPLE.haskala.n--> | 39<!--e:id.al_as_b_COUNTEREXAMPLE.modern.n--> |
| זהות מתועדת דרך ב- | 22<!--e:id.attested_shares_B.mikra.n--> | 86<!--e:id.attested_shares_B.hazal.n--> | 75<!--e:id.attested_shares_B.medieval.n--> | 106<!--e:id.attested_shares_B.haskala.n--> | 182<!--e:id.attested_shares_B.modern.n--> |
| זהות מתועדת דרך מן | 19<!--e:id.attested_shares_MIN.mikra.n--> | 54<!--e:id.attested_shares_MIN.hazal.n--> | 44<!--e:id.attested_shares_MIN.medieval.n--> | 66<!--e:id.attested_shares_MIN.haskala.n--> | 141<!--e:id.attested_shares_MIN.modern.n--> |

מפתח יכול לחלוק גם את ב- וגם את מן, ולכן שתי השורות האחרונות אינן מסתכמות בשורה "המשפחה המשותפת היא ב- או מן" שבטבלה 5.3.

### שיעור הבסיס

**טבלה נ4.** שיעור צירופי היחס שמילת היחס שלהם היא ב- או מן, לפי סיווג הפועל במאמר (הנתונים של איור 5.2). מעמד: תיאורי.

| | מקרא | חז"ל | ימי הביניים | השכלה | עברית מודרנית |
|---|---|---|---|---|---|
| פועלי A/B: מקום ההעתקה (מבנה A) | 61.5%<!--e:base.mikra.A/B: Location PP (Frame A)--> | 56.2%<!--e:base.hazal.A/B: Location PP (Frame A)--> | 61.9%<!--e:base.medieval.A/B: Location PP (Frame A)--> | 55.0%<!--e:base.haskala.A/B: Location PP (Frame A)--> | 58.9%<!--e:base.modern.A/B: Location PP (Frame A)--> |
| פועלי A/B: אובייקט ההעתקה (מבנה B) | 51.8%<!--e:base.mikra.A/B: Locatum PP (Frame B)--> | 64.1%<!--e:base.hazal.A/B: Locatum PP (Frame B)--> | 67.7%<!--e:base.medieval.A/B: Locatum PP (Frame B)--> | 53.3%<!--e:base.haskala.A/B: Locatum PP (Frame B)--> | 48.9%<!--e:base.modern.A/B: Locatum PP (Frame B)--> |
| פועלי A: מקום ההעתקה (מבנה A) | 46.0%<!--e:base.mikra.A: Location PP (Frame A)--> | 41.8%<!--e:base.hazal.A: Location PP (Frame A)--> | 42.9%<!--e:base.medieval.A: Location PP (Frame A)--> | 44.5%<!--e:base.haskala.A: Location PP (Frame A)--> | 37.6%<!--e:base.modern.A: Location PP (Frame A)--> |
| פועלי B: אובייקט ההעתקה (מבנה B) | 75.0%<!--e:base.mikra.B: Locatum PP (Frame B)--> | 66.0%<!--e:base.hazal.B: Locatum PP (Frame B)--> | 68.1%<!--e:base.medieval.B: Locatum PP (Frame B)--> | 79.7%<!--e:base.haskala.B: Locatum PP (Frame B)--> | 76.9%<!--e:base.modern.B: Locatum PP (Frame B)--> |

### טבלה 1 במאמר: מפתחות משולבים

**טבלה נ5.** מספר המקרים שבהם ערך מטבלה 1 נספר בתוך מפתח משולב עם ערך אחר, והמפתח המשולב סווג B. מעמד: ראשי.

| | מקרא | חז"ל | ימי הביניים | השכלה | עברית מודרנית |
|---|---|---|---|---|---|
| מקרים | 0<!--e:t1.combined.mikra--> | 2<!--e:t1.combined.hazal--> | 2<!--e:t1.combined.medieval--> | 2<!--e:t1.combined.haskala--> | 11<!--e:t1.combined.modern--> |

17 המקרים מתייחסים ל-16 מפתחות שונים, משום שמפתח משולב אחד בעברית המודרנית (`בוא.C|סבב.C|~מביא|~סבה`) מכיל שני ערכים מטבלה 1.

### הבניינים

**טבלה נ6.** קבוצות הבניינים לפי מחלקה: הספירות שהמאמר מציין, לעומת ערכי הליבה במקרא לפי מחלקות המערכת. מעמד: תיאורי.

| מחלקה | קבוצת בניינים | המאמר | המערכת (מקרא) |
|---|---|---|---|
| A | קל ונפעל | 45<!--e:tmpl.paper_stated.A.S--> | 11 (55.0%)<!--e:tmpl.mikra.A.S--> |
| A | פיעל, פועל והתפעל | 12<!--e:tmpl.paper_stated.A.I--> | 1 (5.0%)<!--e:tmpl.mikra.A.I--> |
| A | הפעיל והופעל | 38<!--e:tmpl.paper_stated.A.C--> | 8 (40.0%)<!--e:tmpl.mikra.A.C--> |
| A/B | קל ונפעל | 31<!--e:tmpl.paper_stated.A/B.S--> | 33 (50.0%)<!--e:tmpl.mikra.A/B.S--> |
| A/B | פיעל, פועל והתפעל | 7<!--e:tmpl.paper_stated.A/B.I--> | 7 (10.6%)<!--e:tmpl.mikra.A/B.I--> |
| A/B | הפעיל והופעל | 7<!--e:tmpl.paper_stated.A/B.C--> | 26 (39.4%)<!--e:tmpl.mikra.A/B.C--> |
| B | קל ונפעל | 19<!--e:tmpl.paper_stated.B.S--> | 8 (53.3%)<!--e:tmpl.mikra.B.S--> |
| B | פיעל, פועל והתפעל | 15<!--e:tmpl.paper_stated.B.I--> | 3 (20.0%)<!--e:tmpl.mikra.B.I--> |
| B | הפעיל והופעל | 3<!--e:tmpl.paper_stated.B.C--> | 4 (26.7%)<!--e:tmpl.mikra.B.C--> |

לפי המאמר, רק 3<!--p:13--> מתוך 37 פועלי B, כ-10%<!--p:13-->, הם בבניינים הגורמים (עמ' 13); 15<!--p:22--> מתוך 37 פועלי B, כלומר 40%<!--p:22-->, הם בבניין פיעל (עמ' 22); ו-31<!--p:23--> מתוך 45 פועלי A/B, כמעט 70%<!--p:23-->, הם בבניין קל (עמ' 23).

### תשעת הערכים של הפעלים שאיבדו את החילוף

**טבלה נ7.** מופעים בכל מבנה בעברית המודרנית ומחלקה לפי ספים שונים (הנתונים של איור 5.3). מעמד: ראשי (k = 1); רגישות (k = 2 ו-k = 3); גישושי (כללים חזקים בלבד).

| פועל במאמר | ערך | מופעי A | מופעי B | k = 1 | k = 2 | k = 3 | כללים חזקים בלבד | במקרא (k = 1) |
|---|---|---|---|---|---|---|---|---|
| שם | `שים.S` | 2,533<!--e:mh.שים.S.modern_n_a--> | 1,419<!--e:mh.שים.S.modern_n_b--> | A/B<!--e:mh.שים.S.modern_class_k1--> | A/B<!--e:lost.שים.S.modern_class_k2--> | A/B<!--e:lost.שים.S.modern_class_k3--> | A/B<!--e:lost.שים.S.expl_modern_class_strong--> | A/B<!--e:lost.שים.S.mikra_class_k1--> |
| הסיר | `סור.C` | 4,814<!--e:mh.סור.C.modern_n_a--> | 625<!--e:mh.סור.C.modern_n_b--> | A/B<!--e:mh.סור.C.modern_class_k1--> | A/B<!--e:lost.סור.C.modern_class_k2--> | A/B<!--e:lost.סור.C.modern_class_k3--> | A/B<!--e:lost.סור.C.expl_modern_class_strong--> | A/B<!--e:lost.סור.C.mikra_class_k1--> |
| היזה | `נזה.C` | 1<!--e:mh.נזה.C.modern_n_a--> | 0<!--e:mh.נזה.C.modern_n_b--> | A<!--e:mh.נזה.C.modern_class_k1--> | עדות לא מספקת<!--e:lost.נזה.C.modern_class_k2--> | עדות לא מספקת<!--e:lost.נזה.C.modern_class_k3--> | אין עדות חזקה<!--e:lost.נזה.C.expl_modern_class_strong--> | B<!--e:lost.נזה.C.mikra_class_k1--> |
| ירה | `ירה.S` | 5,240<!--e:mh.ירה.S.modern_n_a--> | 412<!--e:mh.ירה.S.modern_n_b--> | A/B<!--e:mh.ירה.S.modern_class_k1--> | A/B<!--e:lost.ירה.S.modern_class_k2--> | A/B<!--e:lost.ירה.S.modern_class_k3--> | A/B<!--e:lost.ירה.S.expl_modern_class_strong--> | A<!--e:lost.ירה.S.mikra_class_k1--> |
| אסף | `אסף.S` | 2,312<!--e:mh.אסף.S.modern_n_a--> | 321<!--e:mh.אסף.S.modern_n_b--> | A/B<!--e:mh.אסף.S.modern_class_k1--> | A/B<!--e:lost.אסף.S.modern_class_k2--> | A/B<!--e:lost.אסף.S.modern_class_k3--> | A/B<!--e:lost.אסף.S.expl_modern_class_strong--> | A/B<!--e:lost.אסף.S.mikra_class_k1--> |
| חסך | `חסך.S` (כתיב מודרני) | 1,916<!--e:mh.חסך.S.modern_n_a--> | 275<!--e:mh.חסך.S.modern_n_b--> | A/B<!--e:mh.חסך.S.modern_class_k1--> | A/B<!--e:lost.חסך.S.modern_class_k2--> | A/B<!--e:lost.חסך.S.modern_class_k3--> | A/B<!--e:lost.חסך.S.expl_modern_class_strong--> | אין מפתח<!--e:lost.חסך.S.mikra_class_k1--> |
| חסך | `חשך.S` (כתיב מקראי) | 2<!--e:mh.חשך.S.modern_n_a--> | 2<!--e:mh.חשך.S.modern_n_b--> | A/B<!--e:mh.חשך.S.modern_class_k1--> | A/B<!--e:lost.חשך.S.modern_class_k2--> | עדות לא מספקת<!--e:lost.חשך.S.modern_class_k3--> | A/B<!--e:lost.חשך.S.expl_modern_class_strong--> | A<!--e:lost.חשך.S.mikra_class_k1--> |
| גזל | `גזל.S` | 500<!--e:mh.גזל.S.modern_n_a--> | 194<!--e:mh.גזל.S.modern_n_b--> | A/B<!--e:mh.גזל.S.modern_class_k1--> | A/B<!--e:lost.גזל.S.modern_class_k2--> | A/B<!--e:lost.גזל.S.modern_class_k3--> | A/B<!--e:lost.גזל.S.expl_modern_class_strong--> | A/B<!--e:lost.גזל.S.mikra_class_k1--> |
| מחה | `מחה.S` | 92<!--e:mh.מחה.S.modern_n_a--> | 17<!--e:mh.מחה.S.modern_n_b--> | A/B<!--e:mh.מחה.S.modern_class_k1--> | A/B<!--e:lost.מחה.S.modern_class_k2--> | A/B<!--e:lost.מחה.S.modern_class_k3--> | A/B<!--e:lost.מחה.S.expl_modern_class_strong--> | A/B<!--e:lost.מחה.S.mikra_class_k1--> |

"אין מפתח" פירושו שבנתוני המקרא שלנו אין מפתח מדויק לערך, ולא שהפועל אינו מופיע במקרא.

### ניתוחים גישושיים

שלושת הניתוחים שלהלן הוגדרו לאחר שתוצאות ההערכה היו ידועות, כדי להבין את מקור ההסכמה הנמוכה. הם יכולים להצביע על כיוון, אך אינם מאששים דבר.

- *זהות במופעים חוזרים (m = 2).* 18<!--e:expl.counterexamples_single_instance_frame.mikra.n--> מתוך 22 הדוגמאות הנגדיות במקרא נשענות על מבנה שתועד במופע אחד בלבד. שאר התוצאות מוצגות בפרק (5.5) ובאיור 5.1.
- *מחלקות מכללים חזקים בלבד.* במפתחות שיש להם קביעות מכללים חזקים (131<!--e:expl.strong_decided_keys.mikra.n--> במקרא, 416<!--e:expl.strong_decided_keys.modern.n--> בעברית המודרנית), ההתאמה לסיווג המאמר עולה כשמתעלמים מן הכללים החלשים: במקרא מ-0.313<!--e:expl.agree_all_rules_on_strong_decided.mikra.share--> ל-0.382<!--e:expl.agree_strong_on_strong_decided.mikra.share-->, ובעברית המודרנית מ-0.370<!--e:expl.agree_all_rules_on_strong_decided.modern.share--> ל-0.409<!--e:expl.agree_strong_on_strong_decided.modern.share-->. במקרא, מתוך 98<!--e:expl.contrary_to_paper_keys.mikra.n--> מפתחות שמחלקתם סותרת את המאמר, ב-33<!--e:expl.contrary_weak_only.mikra.n--> הסתירה נשענת על כללים חלשים בלבד, וב-39<!--e:expl.contrary_single_instance.mikra.n--> על מופע בודד.
- *המשפחה השכיחה.* השוואה של מילת היחס השכיחה ביותר בכל מבנה, במקום כל משפחה משותפת, מחמירה יותר מטענת המאמר, שעוסקת במה שהפועל מתיר. היא מדווחת בטבלאות התוצאות בלבד (`identity_m123.csv`).

**פעלים לאורך התקופות.** הטבלה `verb_by_period.csv` מציגה לכל מפתח את המחלקה, מספר המופעים ותוצאת מבחן הזהות בכל מאגר. היא מאפשרת להשוות פעלים בודדים בין התקופות, אבל הערכים בה הם קביעות שלא נבדקו.

## נ3 עקיבות המספרים

<!-- APPENDIX-A START -->
כל מספר בפרק ובקובץ זה שנלקח מן התוצאות מסומן בתג נסתר, והסקריפט `scripts/section5_qc.py` בודק שהוא זהה לערך שבמפת הראיות. הטבלה נבנית מחדש מן התגים בכל הרצה.

| # | הערך | מופיע ב- | מזהה הראיה | מקור | בורר | שדה | מעמד |
|---|---|---|---|---|---|---|---|
| 1 | 210 | פרק | `lex.entries` | `config/locative_verbs.yaml` | entries | count | primary |
| 2 | 178 | פרק | `lex.core.total` | `config/locative_verbs.yaml` | status=core | count | primary |
| 3 | 96 | פרק | `lex.core.A` | `config/locative_verbs.yaml` | status=core, class=A | count | primary |
| 4 | 45 | פרק | `lex.core.A/B` | `config/locative_verbs.yaml` | status=core, class=A/B | count | primary |
| 5 | 37 | פרק | `lex.core.B` | `config/locative_verbs.yaml` | status=core, class=B | count | primary |
| 6 | 21 | פרק | `lex.mh_supplement.-` | `config/locative_verbs.yaml` | status=mh_supplement, class=- | count | primary |
| 7 | 11 | פרק | `lex.paper_other.total` | `config/locative_verbs.yaml` | status=paper_other | count | primary |
| 8 | 380 | פרק | `cls.keys.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys | mikra_n | primary |
| 9 | 1,320 | פרק | `cls.keys.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys | modern_n | primary |
| 10 | 218 | פרק | `g6.mikra.n` | `results/loc/section5_figures/evidence_sources/mikra-test.score.json` | sets.clean.variants.R0 | n | primary |
| 11 | 242 | פרק | `g6.modern.n` | `results/loc/section5_figures/evidence_sources/modern-test.score.json` | sets.clean.variants.R0 | n | primary |
| 12 | 0.156 | פרק | `g6.mikra.macro_f1` | `results/loc/section5_figures/evidence_sources/mikra-test.score.json` | sets.clean.variants.R0 | macro_f1 | primary |
| 13 | 0.230 | פרק | `g6.modern.macro_f1` | `results/loc/section5_figures/evidence_sources/modern-test.score.json` | sets.clean.variants.R0 | macro_f1 | primary |
| 14 | 10/21 | פרק | `g6.mikra.A.precision` | `results/loc/section5_figures/evidence_sources/mikra-test.score.json` | sets.clean.variants.R0.A | tp/(tp+fp) | primary |
| 15 | 6/12 | פרק | `g6.modern.A.precision` | `results/loc/section5_figures/evidence_sources/modern-test.score.json` | sets.clean.variants.R0.A | tp/(tp+fp) | primary |
| 16 | 10/85 | פרק | `g6.mikra.A.recall` | `results/loc/section5_figures/evidence_sources/mikra-test.score.json` | sets.clean.variants.R0.A | tp/(tp+fn) | primary |
| 17 | 6/67 | פרק | `g6.modern.A.recall` | `results/loc/section5_figures/evidence_sources/modern-test.score.json` | sets.clean.variants.R0.A | tp/(tp+fn) | primary |
| 18 | 3/19 | פרק | `g6.mikra.B.precision` | `results/loc/section5_figures/evidence_sources/mikra-test.score.json` | sets.clean.variants.R0.B | tp/(tp+fp) | primary |
| 19 | 6/16 | פרק | `g6.modern.B.precision` | `results/loc/section5_figures/evidence_sources/modern-test.score.json` | sets.clean.variants.R0.B | tp/(tp+fp) | primary |
| 20 | 3/30 | פרק | `g6.mikra.B.recall` | `results/loc/section5_figures/evidence_sources/mikra-test.score.json` | sets.clean.variants.R0.B | tp/(tp+fn) | primary |
| 21 | 6/23 | פרק | `g6.modern.B.recall` | `results/loc/section5_figures/evidence_sources/modern-test.score.json` | sets.clean.variants.R0.B | tp/(tp+fn) | primary |
| 22 | 0.555 | פרק | `g6.mikra.undetermined` | `results/loc/section5_figures/evidence_sources/mikra-test.score.json` | sets.clean.variants.R0 | share_undetermined | primary |
| 23 | 0.442 | פרק | `g6.modern.undetermined` | `results/loc/section5_figures/evidence_sources/modern-test.score.json` | sets.clean.variants.R0 | share_undetermined | primary |
| 24 | 4/5 | פרק | `dev.mikra.strong` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | dev.mikra.decided.strong_rules | agree/n | primary |
| 25 | 7/8 | פרק | `dev.modern.strong` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | dev.modern.decided.strong_rules | agree/n | primary |
| 26 | 14/16 | פרק | `paperex.complementary` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | paper.by_rule.complementary | agree/n | primary |
| 27 | 4/11 | פרק | `dev.mikra.weak` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | dev.mikra.decided.weak_rules | agree/n | primary |
| 28 | 6/10 | פרק | `dev.modern.weak` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | dev.modern.decided.weak_rules | agree/n | primary |
| 29 | 44/46 | פרק | `anchor.agree` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | anchor | agree/n | primary |
| 30 | 0.855–0.988 | פרק | `anchor.wilson` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | anchor | wilson95 | primary |
| 31 | 0.202 | פרק | `bhsa.frozen.class_vs_paper` | `results/loc/section5_figures/evidence_sources/mikra-bhsa-compare-summary.json` | frozen | class_vs_paper_accuracy | sensitivity |
| 32 | 0.290 | פרק | `bhsa.bhsa.class_vs_paper` | `results/loc/section5_figures/evidence_sources/mikra-bhsa-compare-summary.json` | bhsa | class_vs_paper_accuracy | sensitivity |
| 33 | 22/61 | פרק | `bhsa.frozen.ce_of_testable` | `results/loc/section5_figures/evidence_sources/mikra-bhsa-compare-summary.json` | frozen.identity_strict | COUNTEREXAMPLE/(COUNTEREXAMPLE+IDENTITY_ATTESTED) | sensitivity |
| 34 | 20/61 | פרק | `bhsa.bhsa.ce_of_testable` | `results/loc/section5_figures/evidence_sources/mikra-bhsa-compare-summary.json` | bhsa.identity_strict | COUNTEREXAMPLE/(COUNTEREXAMPLE+IDENTITY_ATTESTED) | sensitivity |
| 35 | 12,016 | פרק | `cov.instances.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=coverage, measure=instances | mikra_n | primary |
| 36 | 162,221 | פרק | `cov.instances.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=coverage, measure=instances | hazal_n | primary |
| 37 | 80,448 | פרק | `cov.instances.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=coverage, measure=instances | medieval_n | primary |
| 38 | 116,245 | פרק | `cov.instances.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=coverage, measure=instances | haskala_n | primary |
| 39 | 2,073,863 | פרק | `cov.instances.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=coverage, measure=instances | modern_n | primary |
| 40 | 24.5% | פרק | `out.decided_A_or_B.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=decided_A_or_B | mikra_value | primary |
| 41 | 17.2% | פרק | `out.decided_A_or_B.hazal.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=decided_A_or_B | hazal_value | primary |
| 42 | 15.1% | פרק | `out.decided_A_or_B.medieval.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=decided_A_or_B | medieval_value | primary |
| 43 | 21.0% | פרק | `out.decided_A_or_B.haskala.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=decided_A_or_B | haskala_value | primary |
| 44 | 22.4% | פרק | `out.decided_A_or_B.modern.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=decided_A_or_B | modern_value | primary |
| 45 | 69.0% | פרק + משלים | `out.UNDETERMINED.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=UNDETERMINED | mikra_value | primary |
| 46 | 78.9% | פרק + משלים | `out.UNDETERMINED.hazal.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=UNDETERMINED | hazal_value | primary |
| 47 | 80.4% | פרק + משלים | `out.UNDETERMINED.medieval.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=UNDETERMINED | medieval_value | primary |
| 48 | 72.9% | פרק + משלים | `out.UNDETERMINED.haskala.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=UNDETERMINED | haskala_value | primary |
| 49 | 69.4% | פרק + משלים | `out.UNDETERMINED.modern.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=UNDETERMINED | modern_value | primary |
| 50 | 750 | פרק | `cls.keys.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys | hazal_n | primary |
| 51 | 623 | פרק | `cls.keys.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys | medieval_n | primary |
| 52 | 812 | פרק | `cls.keys.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys | haskala_n | primary |
| 53 | 62 | פרק | `cls.A.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=A | mikra_n | primary |
| 54 | 101 | פרק | `cls.A.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=A | hazal_n | primary |
| 55 | 93 | פרק | `cls.A.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=A | medieval_n | primary |
| 56 | 131 | פרק | `cls.A.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=A | haskala_n | primary |
| 57 | 294 | פרק | `cls.A.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=A | modern_n | primary |
| 58 | 100 | פרק | `cls.A/B.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=A/B | mikra_n | primary |
| 59 | 202 | פרק | `cls.A/B.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=A/B | hazal_n | primary |
| 60 | 159 | פרק | `cls.A/B.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=A/B | medieval_n | primary |
| 61 | 213 | פרק | `cls.A/B.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=A/B | haskala_n | primary |
| 62 | 330 | פרק | `cls.A/B.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=A/B | modern_n | primary |
| 63 | 38 | פרק | `cls.B.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=B | mikra_n | primary |
| 64 | 59 | פרק | `cls.B.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=B | hazal_n | primary |
| 65 | 36 | פרק | `cls.B.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=B | medieval_n | primary |
| 66 | 55 | פרק | `cls.B.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=B | haskala_n | primary |
| 67 | 87 | פרק | `cls.B.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=B | modern_n | primary |
| 68 | 168 | פרק | `cls.INSUFFICIENT_EVIDENCE.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=INSUFFICIENT_EVIDENCE | mikra_n | primary |
| 69 | 356 | פרק | `cls.INSUFFICIENT_EVIDENCE.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=INSUFFICIENT_EVIDENCE | hazal_n | primary |
| 70 | 313 | פרק | `cls.INSUFFICIENT_EVIDENCE.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=INSUFFICIENT_EVIDENCE | medieval_n | primary |
| 71 | 385 | פרק | `cls.INSUFFICIENT_EVIDENCE.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=INSUFFICIENT_EVIDENCE | haskala_n | primary |
| 72 | 567 | פרק | `cls.INSUFFICIENT_EVIDENCE.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=INSUFFICIENT_EVIDENCE | modern_n | primary |
| 73 | 20.2% | פרק | `cvp.class_equals_paper.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=class_vs_paper, measure=class_equals_paper | mikra_value | primary |
| 74 | 18.2% | פרק | `cvp.class_equals_paper.hazal.share` | `results/loc/section5/cross_period_wide.csv` | section=class_vs_paper, measure=class_equals_paper | hazal_value | primary |
| 75 | 16.9% | פרק | `cvp.class_equals_paper.medieval.share` | `results/loc/section5/cross_period_wide.csv` | section=class_vs_paper, measure=class_equals_paper | medieval_value | primary |
| 76 | 18.9% | פרק | `cvp.class_equals_paper.haskala.share` | `results/loc/section5/cross_period_wide.csv` | section=class_vs_paper, measure=class_equals_paper | haskala_value | primary |
| 77 | 23.5% | פרק | `cvp.class_equals_paper.modern.share` | `results/loc/section5/cross_period_wide.csv` | section=class_vs_paper, measure=class_equals_paper | modern_value | primary |
| 78 | 2,620 | פרק + משלים | `undet.mikra.no_object` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | extract.mikra.outcome_reason | outcome=UNDETERMINED, reason=no_object | primary |
| 79 | 2,264 | פרק + משלים | `undet.mikra.no_arguments` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | extract.mikra.outcome_reason | outcome=UNDETERMINED, reason=no_arguments | primary |
| 80 | 46.0% | פרק | `weak.mikra` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | extract.mikra | weak_share_of_decided | primary |
| 81 | 37.1% | פרק | `weak.modern` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | extract.modern | weak_share_of_decided | primary |
| 82 | 89 | פרק | `conf.mikra.A->INSUFFICIENT_EVIDENCE` | `results/loc/section5/strong_classes.csv` | corpus=mikra, paper_comparable=true, paper_class=A, class=INSUFFICIENT_EVIDENCE | count (class = the primary all-rule class) | primary |
| 83 | 60 | פרק | `conf.mikra.A->A/B` | `results/loc/section5/strong_classes.csv` | corpus=mikra, paper_comparable=true, paper_class=A, class=A/B | count (class = the primary all-rule class) | primary |
| 84 | 37 | פרק | `conf.mikra.A->A` | `results/loc/section5/strong_classes.csv` | corpus=mikra, paper_comparable=true, paper_class=A, class=A | count (class = the primary all-rule class) | primary |
| 85 | 165 | פרק | `conf.modern.A->A/B` | `results/loc/section5/strong_classes.csv` | corpus=modern, paper_comparable=true, paper_class=A, class=A/B | count (class = the primary all-rule class) | primary |
| 86 | 283 | פרק | `conf.modern.A->INSUFFICIENT_EVIDENCE` | `results/loc/section5/strong_classes.csv` | corpus=modern, paper_comparable=true, paper_class=A, class=INSUFFICIENT_EVIDENCE | count (class = the primary all-rule class) | primary |
| 87 | 100 | פרק + משלים | `sens.keys_class_changes_at_k2.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys_class_changes_at_k2 | mikra_n | sensitivity |
| 88 | 26.3% | פרק | `sens.keys_class_changes_at_k2.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys_class_changes_at_k2 | mikra_value | sensitivity |
| 89 | 138 | פרק + משלים | `sens.keys_class_changes_at_k3.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys_class_changes_at_k3 | mikra_n | sensitivity |
| 90 | 36.3% | פרק | `sens.keys_class_changes_at_k3.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys_class_changes_at_k3 | mikra_value | sensitivity |
| 91 | 100 | פרק | `id.keys_A/B.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=keys_A/B | mikra_n | primary |
| 92 | 202 | פרק | `id.keys_A/B.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=keys_A/B | hazal_n | primary |
| 93 | 159 | פרק | `id.keys_A/B.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=keys_A/B | medieval_n | primary |
| 94 | 213 | פרק | `id.keys_A/B.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=keys_A/B | haskala_n | primary |
| 95 | 330 | פרק | `id.keys_A/B.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=keys_A/B | modern_n | primary |
| 96 | 39 | פרק | `id.IDENTITY_ATTESTED.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=IDENTITY_ATTESTED | mikra_n | primary |
| 97 | 103 | פרק | `id.IDENTITY_ATTESTED.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=IDENTITY_ATTESTED | hazal_n | primary |
| 98 | 84 | פרק | `id.IDENTITY_ATTESTED.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=IDENTITY_ATTESTED | medieval_n | primary |
| 99 | 129 | פרק | `id.IDENTITY_ATTESTED.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=IDENTITY_ATTESTED | haskala_n | primary |
| 100 | 220 | פרק | `id.IDENTITY_ATTESTED.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=IDENTITY_ATTESTED | modern_n | primary |
| 101 | 33 | פרק | `id.attested_shares_B_or_MIN.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_B_or_MIN | mikra_n | primary |
| 102 | 95 | פרק | `id.attested_shares_B_or_MIN.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_B_or_MIN | hazal_n | primary |
| 103 | 81 | פרק | `id.attested_shares_B_or_MIN.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_B_or_MIN | medieval_n | primary |
| 104 | 115 | פרק | `id.attested_shares_B_or_MIN.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_B_or_MIN | haskala_n | primary |
| 105 | 205 | פרק | `id.attested_shares_B_or_MIN.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_B_or_MIN | modern_n | primary |
| 106 | 22 | פרק | `id.COUNTEREXAMPLE.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=COUNTEREXAMPLE | mikra_n | primary |
| 107 | 25 | פרק | `id.COUNTEREXAMPLE.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=COUNTEREXAMPLE | hazal_n | primary |
| 108 | 22 | פרק | `id.COUNTEREXAMPLE.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=COUNTEREXAMPLE | medieval_n | primary |
| 109 | 35 | פרק | `id.COUNTEREXAMPLE.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=COUNTEREXAMPLE | haskala_n | primary |
| 110 | 40 | פרק | `id.COUNTEREXAMPLE.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=COUNTEREXAMPLE | modern_n | primary |
| 111 | 39 | פרק | `id.NOT_TESTABLE.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=NOT_TESTABLE | mikra_n | primary |
| 112 | 74 | פרק | `id.NOT_TESTABLE.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=NOT_TESTABLE | hazal_n | primary |
| 113 | 53 | פרק | `id.NOT_TESTABLE.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=NOT_TESTABLE | medieval_n | primary |
| 114 | 49 | פרק | `id.NOT_TESTABLE.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=NOT_TESTABLE | haskala_n | primary |
| 115 | 70 | פרק | `id.NOT_TESTABLE.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=NOT_TESTABLE | modern_n | primary |
| 116 | 5 | פרק | `pab.mikra.IDENTITY_ATTESTED` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=mikra (rows = the 45 core A/B entries) | count of m1=IDENTITY_ATTESTED | descriptive |
| 117 | 20 | פרק | `pab.hazal.IDENTITY_ATTESTED` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=hazal (rows = the 45 core A/B entries) | count of m1=IDENTITY_ATTESTED | descriptive |
| 118 | 15 | פרק | `pab.medieval.IDENTITY_ATTESTED` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=medieval (rows = the 45 core A/B entries) | count of m1=IDENTITY_ATTESTED | descriptive |
| 119 | 27 | פרק | `pab.haskala.IDENTITY_ATTESTED` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=haskala (rows = the 45 core A/B entries) | count of m1=IDENTITY_ATTESTED | descriptive |
| 120 | 31 | פרק | `pab.modern.IDENTITY_ATTESTED` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=modern (rows = the 45 core A/B entries) | count of m1=IDENTITY_ATTESTED | descriptive |
| 121 | 4 | פרק | `pab.mikra.COUNTEREXAMPLE` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=mikra (rows = the 45 core A/B entries) | count of m1=COUNTEREXAMPLE | descriptive |
| 122 | 3 | פרק | `pab.hazal.COUNTEREXAMPLE` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=hazal (rows = the 45 core A/B entries) | count of m1=COUNTEREXAMPLE | descriptive |
| 123 | 5 | פרק | `pab.medieval.COUNTEREXAMPLE` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=medieval (rows = the 45 core A/B entries) | count of m1=COUNTEREXAMPLE | descriptive |
| 124 | 3 | פרק | `pab.haskala.COUNTEREXAMPLE` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=haskala (rows = the 45 core A/B entries) | count of m1=COUNTEREXAMPLE | descriptive |
| 125 | 4 | פרק | `pab.modern.COUNTEREXAMPLE` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=modern (rows = the 45 core A/B entries) | count of m1=COUNTEREXAMPLE | descriptive |
| 126 | 36 | פרק | `pab.mikra.NOT_TESTABLE` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=mikra (rows = the 45 core A/B entries) | count of m1=NOT_TESTABLE | descriptive |
| 127 | 22 | פרק | `pab.hazal.NOT_TESTABLE` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=hazal (rows = the 45 core A/B entries) | count of m1=NOT_TESTABLE | descriptive |
| 128 | 25 | פרק | `pab.medieval.NOT_TESTABLE` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=medieval (rows = the 45 core A/B entries) | count of m1=NOT_TESTABLE | descriptive |
| 129 | 15 | פרק | `pab.haskala.NOT_TESTABLE` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=haskala (rows = the 45 core A/B entries) | count of m1=NOT_TESTABLE | descriptive |
| 130 | 10 | פרק | `pab.modern.NOT_TESTABLE` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=modern (rows = the 45 core A/B entries) | count of m1=NOT_TESTABLE | descriptive |
| 131 | 10 | פרק | `pab.mikra.absent` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=mikra (rows = the 45 core A/B entries) | count of exact_key_present=false | descriptive |
| 132 | 7 | פרק | `pab.hazal.absent` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=hazal (rows = the 45 core A/B entries) | count of exact_key_present=false | descriptive |
| 133 | 7 | פרק | `pab.medieval.absent` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=medieval (rows = the 45 core A/B entries) | count of exact_key_present=false | descriptive |
| 134 | 5 | פרק | `pab.haskala.absent` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=haskala (rows = the 45 core A/B entries) | count of exact_key_present=false | descriptive |
| 135 | 7 | פרק | `pab.modern.absent` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=modern (rows = the 45 core A/B entries) | count of exact_key_present=false | descriptive |
| 136 | 41 | פרק + משלים | `id.al_as_b_IDENTITY_ATTESTED.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=al_as_b_IDENTITY_ATTESTED | mikra_n | primary |
| 137 | 9 | פרק | `pab.mikra.testable` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=mikra (rows = the 45 core A/B entries) | count of m1 in (IDENTITY_ATTESTED, COUNTEREXAMPLE) | descriptive |
| 138 | 35 | פרק | `pab.modern.testable` | `results/loc/section5/identity_paper_ab_entries.csv` | corpus=modern (rows = the 45 core A/B entries) | count of m1 in (IDENTITY_ATTESTED, COUNTEREXAMPLE) | descriptive |
| 139 | 46.0% | פרק + משלים | `base.mikra.A: Location PP (Frame A)` | `results/loc/section5/base_rate_summary.csv` | corpus=mikra, grouping=paper_class, group=A: Location PP (Frame A) | share_B_or_MIN | descriptive |
| 140 | 61.5% | פרק + משלים | `base.mikra.A/B: Location PP (Frame A)` | `results/loc/section5/base_rate_summary.csv` | corpus=mikra, grouping=paper_class, group=A/B: Location PP (Frame A) | share_B_or_MIN | descriptive |
| 141 | 42.7%–49.3% | פרק | `base.mikra.A: Location PP (Frame A).ci95` | `results/loc/section5/base_rate_summary.csv` | corpus=mikra, grouping=paper_class, group=A: Location PP (Frame A) | ci95_low, ci95_high | descriptive |
| 142 | 51.5%–70.6% | פרק | `base.mikra.A/B: Location PP (Frame A).ci95` | `results/loc/section5/base_rate_summary.csv` | corpus=mikra, grouping=paper_class, group=A/B: Location PP (Frame A) | ci95_low, ci95_high | descriptive |
| 143 | 37.6% | פרק + משלים | `base.modern.A: Location PP (Frame A)` | `results/loc/section5/base_rate_summary.csv` | corpus=modern, grouping=paper_class, group=A: Location PP (Frame A) | share_B_or_MIN | descriptive |
| 144 | 58.9% | פרק + משלים | `base.modern.A/B: Location PP (Frame A)` | `results/loc/section5/base_rate_summary.csv` | corpus=modern, grouping=paper_class, group=A/B: Location PP (Frame A) | share_B_or_MIN | descriptive |
| 145 | 5 | פרק | `expl.m2_COUNTEREXAMPLE.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity_m, measure=m2_COUNTEREXAMPLE | mikra_n | exploratory |
| 146 | 19 | פרק | `expl.m2_IDENTITY_ATTESTED.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity_m, measure=m2_IDENTITY_ATTESTED | mikra_n | exploratory |
| 147 | 21 | פרק | `expl.counterexamples_not_ce_at_m2.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity_m, measure=counterexamples_not_ce_at_m2 | mikra_n | exploratory |
| 148 | 19 | פרק | `expl.m2_COUNTEREXAMPLE.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=identity_m, measure=m2_COUNTEREXAMPLE | modern_n | exploratory |
| 149 | 170 | פרק | `expl.m2_IDENTITY_ATTESTED.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=identity_m, measure=m2_IDENTITY_ATTESTED | modern_n | exploratory |
| 150 | 18 | פרק | `t1.entries` | `results/loc/section5/table1.csv` | all rows | count of distinct entry_id | primary |
| 151 | 21 | פרק | `t1.rows` | `results/loc/section5/table1.csv` | violates_table1=true | count | primary |
| 152 | 4 | פרק | `t1.own` | `results/loc/section5/table1.csv` | violates_table1=true AND the key's non-~ members = [entry_id] | count | primary |
| 153 | `גלה.C` | פרק | `t1.own.mikra.גלה.C` | `results/loc/section5/table1.csv` | corpus=mikra, entry_id=גלה.C | verb_key (class B) | primary |
| 154 | `נטה.C\¦~נטה.S` | פרק | `t1.own.mikra.נטה.C` | `results/loc/section5/table1.csv` | corpus=mikra, entry_id=נטה.C | verb_key (class B) | primary |
| 155 | `סער.I\¦~form\¦~מרתק` | פרק | `t1.own.medieval.סער.I` | `results/loc/section5/table1.csv` | corpus=medieval, entry_id=סער.I | verb_key (class B) | primary |
| 156 | `אסף.S\¦~אוסף\¦~נשאל` | פרק | `t1.own.haskala.אסף.S` | `results/loc/section5/table1.csv` | corpus=haskala, entry_id=אסף.S | verb_key (class B) | primary |
| 157 | 17 | פרק | `t1.combined` | `results/loc/section5/table1.csv` | violates_table1=true AND the key joins entry_id with another lexicon entry | count | primary |
| 158 | 16 | פרק | `t1.combined.distinct_keys` | `results/loc/section5/table1.csv` | as t1.combined | count of distinct (corpus, verb_key) | primary |
| 159 | 26 (39.4%) | פרק + משלים | `tmpl.mikra.A/B.C` | `results/loc/section5/templates.csv` | corpus=mikra, scope=exact_core_keys, class=A/B, template=C | n (share_of_single_template_keys) | descriptive |
| 160 | 44 | פרק | `mh.rows` | `results/loc/section5/mh_predictions.csv` | all rows | count | primary |
| 161 | 16 | פרק | `mh.preserved_alternation.consistent` | `results/loc/section5/mh_predictions.csv` | prediction=preserved_alternation, verdict_k1=consistent | count | primary |
| 162 | 1 | פרק | `mh.lost_frame_A_survives.consistent` | `results/loc/section5/mh_predictions.csv` | prediction=lost_frame_A_survives, verdict_k1=consistent | count | primary |
| 163 | 8 | פרק | `mh.lost_frame_A_survives.inconsistent` | `results/loc/section5/mh_predictions.csv` | prediction=lost_frame_A_survives, verdict_k1=inconsistent | count | primary |
| 164 | 3 | פרק | `mh.mh_alternates.consistent` | `results/loc/section5/mh_predictions.csv` | prediction=mh_alternates, verdict_k1=consistent | count | primary |
| 165 | 1 | פרק | `mh.mh_alternates.inconsistent` | `results/loc/section5/mh_predictions.csv` | prediction=mh_alternates, verdict_k1=inconsistent | count | primary |
| 166 | 1 | פרק | `mh.mh_alternates.insufficient_evidence` | `results/loc/section5/mh_predictions.csv` | prediction=mh_alternates, verdict_k1=insufficient_evidence | count | primary |
| 167 | 3 | פרק | `mh.mh_new_alternator.consistent` | `results/loc/section5/mh_predictions.csv` | prediction=mh_new_alternator, verdict_k1=consistent | count | primary |
| 168 | 6 | פרק | `mh.mh_new_alternator.insufficient_evidence` | `results/loc/section5/mh_predictions.csv` | prediction=mh_new_alternator, verdict_k1=insufficient_evidence | count | primary |
| 169 | 5 | פרק | `mh.mh_manner_locative.consistent` | `results/loc/section5/mh_predictions.csv` | prediction=mh_manner_locative, verdict_k1=consistent | count | primary |
| 170 | 2 | פרק | `neverb.violations` | `results/loc/section5/mh_never_b.csv` | violates_paper_class=true | count | primary |
| 171 | 148 | פרק | `neverb.entries` | `results/loc/section5/mh_never_b.csv` | all rows | count | primary |
| 172 | 9 | פרק | `lost.entries` | `results/loc/section5/mh_predictions.csv` | prediction=lost_frame_A_survives; paper verb = bh_counterpart if set, else entry | count | primary |
| 173 | 8 | פרק | `lost.paper_verbs` | `results/loc/section5/mh_predictions.csv` | prediction=lost_frame_A_survives; paper verb = bh_counterpart if set, else entry | count of distinct paper verbs | primary |
| 174 | 7 | פרק | `lost.inconsistent.paper_verbs` | `results/loc/section5/mh_predictions.csv` | prediction=lost_frame_A_survives; paper verb = bh_counterpart if set, else entry, verdict_k1=inconsistent | count of distinct paper verbs | primary |
| 175 | 8 | פרק | `lost.inconsistent.entries` | `results/loc/section5/mh_predictions.csv` | prediction=lost_frame_A_survives; paper verb = bh_counterpart if set, else entry, verdict_k1=inconsistent | count | primary |
| 176 | 1,419 | פרק + משלים | `mh.שים.S.modern_n_b` | `results/loc/section5/mh_predictions.csv` | entry=שים.S | modern_n_b | primary |
| 177 | 3,289 | פרק | `mh.משך.S.modern_n_b` | `results/loc/section5/mh_predictions.csv` | entry=משך.S | modern_n_b | primary |
| 178 | 4,183 | פרק | `mh.משך.S.modern_n_a` | `results/loc/section5/mh_predictions.csv` | entry=משך.S | modern_n_a | primary |
| 179 | 39.0% | פרק | `id.IDENTITY_ATTESTED.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=IDENTITY_ATTESTED | mikra_value | primary |
| 180 | 66.7% | פרק | `id.IDENTITY_ATTESTED.modern.share` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=IDENTITY_ATTESTED | modern_value | primary |
| 181 | 39.0% | פרק | `id.NOT_TESTABLE.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=NOT_TESTABLE | mikra_value | primary |
| 182 | 21.2% | פרק | `id.NOT_TESTABLE.modern.share` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=NOT_TESTABLE | modern_value | primary |
| 183 | 51.0% | פרק | `id.IDENTITY_ATTESTED.hazal.share` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=IDENTITY_ATTESTED | hazal_value | primary |
| 184 | 60.6% | פרק | `id.IDENTITY_ATTESTED.haskala.share` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=IDENTITY_ATTESTED | haskala_value | primary |
| 185 | 0.307 | משלים | `g5.pooled.R0` | `annotation/gold/VALIDATION_CHOICE.json` | choice.pooled_macro_f1 | R0 | primary |
| 186 | 0.333 | משלים | `g5.pooled.R1` | `annotation/gold/VALIDATION_CHOICE.json` | choice.pooled_macro_f1 | R1 | primary |
| 187 | 0.325 | משלים | `g5.pooled.R2` | `annotation/gold/VALIDATION_CHOICE.json` | choice.pooled_macro_f1 | R2 | primary |
| 188 | 1.0 | משלים | `g5.mcnemar_p` | `annotation/gold/VALIDATION_CHOICE.json` | choice.mcnemar.R1_vs_R0 | p | primary |
| 189 | R0 | משלים | `g5.chosen` | `annotation/gold/VALIDATION_CHOICE.json` | choice | chosen | primary |
| 190 | 15.6% | משלים | `out.A.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=A | mikra_value | primary |
| 191 | 11.4% | משלים | `out.A.hazal.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=A | hazal_value | primary |
| 192 | 10.0% | משלים | `out.A.medieval.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=A | medieval_value | primary |
| 193 | 12.7% | משלים | `out.A.haskala.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=A | haskala_value | primary |
| 194 | 16.4% | משלים | `out.A.modern.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=A | modern_value | primary |
| 195 | 8.9% | משלים | `out.B.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=B | mikra_value | primary |
| 196 | 5.8% | משלים | `out.B.hazal.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=B | hazal_value | primary |
| 197 | 5.1% | משלים | `out.B.medieval.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=B | medieval_value | primary |
| 198 | 8.3% | משלים | `out.B.haskala.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=B | haskala_value | primary |
| 199 | 6.0% | משלים | `out.B.modern.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=B | modern_value | primary |
| 200 | 2.6% | משלים | `out.AMBIGUOUS.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=AMBIGUOUS | mikra_value | primary |
| 201 | 1.7% | משלים | `out.AMBIGUOUS.hazal.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=AMBIGUOUS | hazal_value | primary |
| 202 | 2.0% | משלים | `out.AMBIGUOUS.medieval.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=AMBIGUOUS | medieval_value | primary |
| 203 | 2.7% | משלים | `out.AMBIGUOUS.haskala.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=AMBIGUOUS | haskala_value | primary |
| 204 | 1.6% | משלים | `out.AMBIGUOUS.modern.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=AMBIGUOUS | modern_value | primary |
| 205 | 3.9% | משלים | `out.NON_LOCATIVE.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=NON_LOCATIVE | mikra_value | primary |
| 206 | 2.2% | משלים | `out.NON_LOCATIVE.hazal.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=NON_LOCATIVE | hazal_value | primary |
| 207 | 2.5% | משלים | `out.NON_LOCATIVE.medieval.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=NON_LOCATIVE | medieval_value | primary |
| 208 | 3.5% | משלים | `out.NON_LOCATIVE.haskala.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=NON_LOCATIVE | haskala_value | primary |
| 209 | 6.7% | משלים | `out.NON_LOCATIVE.modern.share` | `results/loc/section5/cross_period_wide.csv` | section=outcome, measure=NON_LOCATIVE | modern_value | primary |
| 210 | 2,018 | משלים | `undet.mikra.do_only_untyped` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | extract.mikra.outcome_reason | outcome=UNDETERMINED, reason=do_only_untyped | primary |
| 211 | 1,272 | משלים | `undet.mikra.animate_or_unclear_pair` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | extract.mikra.outcome_reason | outcome=UNDETERMINED, reason=animate_or_unclear_pair | primary |
| 212 | 451,460 | משלים | `undet.modern.no_object` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | extract.modern.outcome_reason | outcome=UNDETERMINED, reason=no_object | primary |
| 213 | 265,437 | משלים | `undet.modern.no_arguments` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | extract.modern.outcome_reason | outcome=UNDETERMINED, reason=no_arguments | primary |
| 214 | 399,370 | משלים | `undet.modern.do_only_untyped` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | extract.modern.outcome_reason | outcome=UNDETERMINED, reason=do_only_untyped | primary |
| 215 | 316,781 | משלים | `undet.modern.animate_or_unclear_pair` | `results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json` | extract.modern.outcome_reason | outcome=UNDETERMINED, reason=animate_or_unclear_pair | primary |
| 216 | 69.3%–69.4% | משלים | `out.UNDETERMINED.modern.ci95` | `results/loc/section5/cross_period.csv` | corpus=modern, view=full, section=outcome, measure=UNDETERMINED | ci95_low, ci95_high | primary |
| 217 | 5 | משלים | `cls.AMBIGUOUS.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=AMBIGUOUS | mikra_n | primary |
| 218 | 10 | משלים | `cls.AMBIGUOUS.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=AMBIGUOUS | hazal_n | primary |
| 219 | 8 | משלים | `cls.AMBIGUOUS.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=AMBIGUOUS | medieval_n | primary |
| 220 | 9 | משלים | `cls.AMBIGUOUS.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=AMBIGUOUS | haskala_n | primary |
| 221 | 13 | משלים | `cls.AMBIGUOUS.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=AMBIGUOUS | modern_n | primary |
| 222 | 7 | משלים | `cls.NON_LOCATIVE.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=NON_LOCATIVE | mikra_n | primary |
| 223 | 22 | משלים | `cls.NON_LOCATIVE.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=NON_LOCATIVE | hazal_n | primary |
| 224 | 14 | משלים | `cls.NON_LOCATIVE.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=NON_LOCATIVE | medieval_n | primary |
| 225 | 19 | משלים | `cls.NON_LOCATIVE.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=NON_LOCATIVE | haskala_n | primary |
| 226 | 29 | משלים | `cls.NON_LOCATIVE.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=NON_LOCATIVE | modern_n | primary |
| 227 | 346 | משלים | `conf.mikra.comparable` | `results/loc/section5/strong_classes.csv` | corpus=mikra, paper_comparable=true | count | primary |
| 228 | 622 | משלים | `conf.hazal.comparable` | `results/loc/section5/strong_classes.csv` | corpus=hazal, paper_comparable=true | count | primary |
| 229 | 522 | משלים | `conf.medieval.comparable` | `results/loc/section5/strong_classes.csv` | corpus=medieval, paper_comparable=true | count | primary |
| 230 | 656 | משלים | `conf.haskala.comparable` | `results/loc/section5/strong_classes.csv` | corpus=haskala, paper_comparable=true | count | primary |
| 231 | 962 | משלים | `conf.modern.comparable` | `results/loc/section5/strong_classes.csv` | corpus=modern, paper_comparable=true | count | primary |
| 232 | 142 | משלים | `sens.keys_class_changes_at_k2.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys_class_changes_at_k2 | hazal_n | sensitivity |
| 233 | 135 | משלים | `sens.keys_class_changes_at_k2.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys_class_changes_at_k2 | medieval_n | sensitivity |
| 234 | 165 | משלים | `sens.keys_class_changes_at_k2.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys_class_changes_at_k2 | haskala_n | sensitivity |
| 235 | 269 | משלים | `sens.keys_class_changes_at_k2.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys_class_changes_at_k2 | modern_n | sensitivity |
| 236 | 193 | משלים | `sens.keys_class_changes_at_k3.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys_class_changes_at_k3 | hazal_n | sensitivity |
| 237 | 170 | משלים | `sens.keys_class_changes_at_k3.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys_class_changes_at_k3 | medieval_n | sensitivity |
| 238 | 218 | משלים | `sens.keys_class_changes_at_k3.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys_class_changes_at_k3 | haskala_n | sensitivity |
| 239 | 375 | משלים | `sens.keys_class_changes_at_k3.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=class, measure=keys_class_changes_at_k3 | modern_n | sensitivity |
| 240 | 105 | משלים | `id.al_as_b_IDENTITY_ATTESTED.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=al_as_b_IDENTITY_ATTESTED | hazal_n | primary |
| 241 | 86 | משלים | `id.al_as_b_IDENTITY_ATTESTED.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=al_as_b_IDENTITY_ATTESTED | medieval_n | primary |
| 242 | 134 | משלים | `id.al_as_b_IDENTITY_ATTESTED.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=al_as_b_IDENTITY_ATTESTED | haskala_n | primary |
| 243 | 221 | משלים | `id.al_as_b_IDENTITY_ATTESTED.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=al_as_b_IDENTITY_ATTESTED | modern_n | primary |
| 244 | 20 | משלים | `id.al_as_b_COUNTEREXAMPLE.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=al_as_b_COUNTEREXAMPLE | mikra_n | primary |
| 245 | 23 | משלים | `id.al_as_b_COUNTEREXAMPLE.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=al_as_b_COUNTEREXAMPLE | hazal_n | primary |
| 246 | 20 | משלים | `id.al_as_b_COUNTEREXAMPLE.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=al_as_b_COUNTEREXAMPLE | medieval_n | primary |
| 247 | 30 | משלים | `id.al_as_b_COUNTEREXAMPLE.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=al_as_b_COUNTEREXAMPLE | haskala_n | primary |
| 248 | 39 | משלים | `id.al_as_b_COUNTEREXAMPLE.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=al_as_b_COUNTEREXAMPLE | modern_n | primary |
| 249 | 22 | משלים | `id.attested_shares_B.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_B | mikra_n | primary |
| 250 | 86 | משלים | `id.attested_shares_B.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_B | hazal_n | primary |
| 251 | 75 | משלים | `id.attested_shares_B.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_B | medieval_n | primary |
| 252 | 106 | משלים | `id.attested_shares_B.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_B | haskala_n | primary |
| 253 | 182 | משלים | `id.attested_shares_B.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_B | modern_n | primary |
| 254 | 19 | משלים | `id.attested_shares_MIN.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_MIN | mikra_n | primary |
| 255 | 54 | משלים | `id.attested_shares_MIN.hazal.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_MIN | hazal_n | primary |
| 256 | 44 | משלים | `id.attested_shares_MIN.medieval.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_MIN | medieval_n | primary |
| 257 | 66 | משלים | `id.attested_shares_MIN.haskala.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_MIN | haskala_n | primary |
| 258 | 141 | משלים | `id.attested_shares_MIN.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=identity, measure=attested_shares_MIN | modern_n | primary |
| 259 | 56.2% | משלים | `base.hazal.A/B: Location PP (Frame A)` | `results/loc/section5/base_rate_summary.csv` | corpus=hazal, grouping=paper_class, group=A/B: Location PP (Frame A) | share_B_or_MIN | descriptive |
| 260 | 61.9% | משלים | `base.medieval.A/B: Location PP (Frame A)` | `results/loc/section5/base_rate_summary.csv` | corpus=medieval, grouping=paper_class, group=A/B: Location PP (Frame A) | share_B_or_MIN | descriptive |
| 261 | 55.0% | משלים | `base.haskala.A/B: Location PP (Frame A)` | `results/loc/section5/base_rate_summary.csv` | corpus=haskala, grouping=paper_class, group=A/B: Location PP (Frame A) | share_B_or_MIN | descriptive |
| 262 | 51.8% | משלים | `base.mikra.A/B: Locatum PP (Frame B)` | `results/loc/section5/base_rate_summary.csv` | corpus=mikra, grouping=paper_class, group=A/B: Locatum PP (Frame B) | share_B_or_MIN | descriptive |
| 263 | 64.1% | משלים | `base.hazal.A/B: Locatum PP (Frame B)` | `results/loc/section5/base_rate_summary.csv` | corpus=hazal, grouping=paper_class, group=A/B: Locatum PP (Frame B) | share_B_or_MIN | descriptive |
| 264 | 67.7% | משלים | `base.medieval.A/B: Locatum PP (Frame B)` | `results/loc/section5/base_rate_summary.csv` | corpus=medieval, grouping=paper_class, group=A/B: Locatum PP (Frame B) | share_B_or_MIN | descriptive |
| 265 | 53.3% | משלים | `base.haskala.A/B: Locatum PP (Frame B)` | `results/loc/section5/base_rate_summary.csv` | corpus=haskala, grouping=paper_class, group=A/B: Locatum PP (Frame B) | share_B_or_MIN | descriptive |
| 266 | 48.9% | משלים | `base.modern.A/B: Locatum PP (Frame B)` | `results/loc/section5/base_rate_summary.csv` | corpus=modern, grouping=paper_class, group=A/B: Locatum PP (Frame B) | share_B_or_MIN | descriptive |
| 267 | 41.8% | משלים | `base.hazal.A: Location PP (Frame A)` | `results/loc/section5/base_rate_summary.csv` | corpus=hazal, grouping=paper_class, group=A: Location PP (Frame A) | share_B_or_MIN | descriptive |
| 268 | 42.9% | משלים | `base.medieval.A: Location PP (Frame A)` | `results/loc/section5/base_rate_summary.csv` | corpus=medieval, grouping=paper_class, group=A: Location PP (Frame A) | share_B_or_MIN | descriptive |
| 269 | 44.5% | משלים | `base.haskala.A: Location PP (Frame A)` | `results/loc/section5/base_rate_summary.csv` | corpus=haskala, grouping=paper_class, group=A: Location PP (Frame A) | share_B_or_MIN | descriptive |
| 270 | 75.0% | משלים | `base.mikra.B: Locatum PP (Frame B)` | `results/loc/section5/base_rate_summary.csv` | corpus=mikra, grouping=paper_class, group=B: Locatum PP (Frame B) | share_B_or_MIN | descriptive |
| 271 | 66.0% | משלים | `base.hazal.B: Locatum PP (Frame B)` | `results/loc/section5/base_rate_summary.csv` | corpus=hazal, grouping=paper_class, group=B: Locatum PP (Frame B) | share_B_or_MIN | descriptive |
| 272 | 68.1% | משלים | `base.medieval.B: Locatum PP (Frame B)` | `results/loc/section5/base_rate_summary.csv` | corpus=medieval, grouping=paper_class, group=B: Locatum PP (Frame B) | share_B_or_MIN | descriptive |
| 273 | 79.7% | משלים | `base.haskala.B: Locatum PP (Frame B)` | `results/loc/section5/base_rate_summary.csv` | corpus=haskala, grouping=paper_class, group=B: Locatum PP (Frame B) | share_B_or_MIN | descriptive |
| 274 | 76.9% | משלים | `base.modern.B: Locatum PP (Frame B)` | `results/loc/section5/base_rate_summary.csv` | corpus=modern, grouping=paper_class, group=B: Locatum PP (Frame B) | share_B_or_MIN | descriptive |
| 275 | 0 | משלים | `t1.combined.mikra` | `results/loc/section5/table1.csv` | as t1.combined, corpus=mikra | count | primary |
| 276 | 2 | משלים | `t1.combined.hazal` | `results/loc/section5/table1.csv` | as t1.combined, corpus=hazal | count | primary |
| 277 | 2 | משלים | `t1.combined.medieval` | `results/loc/section5/table1.csv` | as t1.combined, corpus=medieval | count | primary |
| 278 | 2 | משלים | `t1.combined.haskala` | `results/loc/section5/table1.csv` | as t1.combined, corpus=haskala | count | primary |
| 279 | 11 | משלים | `t1.combined.modern` | `results/loc/section5/table1.csv` | as t1.combined, corpus=modern | count | primary |
| 280 | 45 | משלים | `tmpl.paper_stated.A.S` | `results/loc/section5/templates.csv` | corpus=paper, scope=paper_stated, class=A, template=S | n | descriptive |
| 281 | 11 (55.0%) | משלים | `tmpl.mikra.A.S` | `results/loc/section5/templates.csv` | corpus=mikra, scope=exact_core_keys, class=A, template=S | n (share_of_single_template_keys) | descriptive |
| 282 | 12 | משלים | `tmpl.paper_stated.A.I` | `results/loc/section5/templates.csv` | corpus=paper, scope=paper_stated, class=A, template=I | n | descriptive |
| 283 | 1 (5.0%) | משלים | `tmpl.mikra.A.I` | `results/loc/section5/templates.csv` | corpus=mikra, scope=exact_core_keys, class=A, template=I | n (share_of_single_template_keys) | descriptive |
| 284 | 38 | משלים | `tmpl.paper_stated.A.C` | `results/loc/section5/templates.csv` | corpus=paper, scope=paper_stated, class=A, template=C | n | descriptive |
| 285 | 8 (40.0%) | משלים | `tmpl.mikra.A.C` | `results/loc/section5/templates.csv` | corpus=mikra, scope=exact_core_keys, class=A, template=C | n (share_of_single_template_keys) | descriptive |
| 286 | 31 | משלים | `tmpl.paper_stated.A/B.S` | `results/loc/section5/templates.csv` | corpus=paper, scope=paper_stated, class=A/B, template=S | n | descriptive |
| 287 | 33 (50.0%) | משלים | `tmpl.mikra.A/B.S` | `results/loc/section5/templates.csv` | corpus=mikra, scope=exact_core_keys, class=A/B, template=S | n (share_of_single_template_keys) | descriptive |
| 288 | 7 | משלים | `tmpl.paper_stated.A/B.I` | `results/loc/section5/templates.csv` | corpus=paper, scope=paper_stated, class=A/B, template=I | n | descriptive |
| 289 | 7 (10.6%) | משלים | `tmpl.mikra.A/B.I` | `results/loc/section5/templates.csv` | corpus=mikra, scope=exact_core_keys, class=A/B, template=I | n (share_of_single_template_keys) | descriptive |
| 290 | 7 | משלים | `tmpl.paper_stated.A/B.C` | `results/loc/section5/templates.csv` | corpus=paper, scope=paper_stated, class=A/B, template=C | n | descriptive |
| 291 | 19 | משלים | `tmpl.paper_stated.B.S` | `results/loc/section5/templates.csv` | corpus=paper, scope=paper_stated, class=B, template=S | n | descriptive |
| 292 | 8 (53.3%) | משלים | `tmpl.mikra.B.S` | `results/loc/section5/templates.csv` | corpus=mikra, scope=exact_core_keys, class=B, template=S | n (share_of_single_template_keys) | descriptive |
| 293 | 15 | משלים | `tmpl.paper_stated.B.I` | `results/loc/section5/templates.csv` | corpus=paper, scope=paper_stated, class=B, template=I | n | descriptive |
| 294 | 3 (20.0%) | משלים | `tmpl.mikra.B.I` | `results/loc/section5/templates.csv` | corpus=mikra, scope=exact_core_keys, class=B, template=I | n (share_of_single_template_keys) | descriptive |
| 295 | 3 | משלים | `tmpl.paper_stated.B.C` | `results/loc/section5/templates.csv` | corpus=paper, scope=paper_stated, class=B, template=C | n | descriptive |
| 296 | 4 (26.7%) | משלים | `tmpl.mikra.B.C` | `results/loc/section5/templates.csv` | corpus=mikra, scope=exact_core_keys, class=B, template=C | n (share_of_single_template_keys) | descriptive |
| 297 | 2,533 | משלים | `mh.שים.S.modern_n_a` | `results/loc/section5/mh_predictions.csv` | entry=שים.S | modern_n_a | primary |
| 298 | A/B | משלים | `mh.שים.S.modern_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=שים.S | modern_class_k1 | primary |
| 299 | A/B | משלים | `lost.שים.S.modern_class_k2` | `results/loc/section5/mh_predictions.csv` | entry=שים.S | modern_class_k2 | sensitivity |
| 300 | A/B | משלים | `lost.שים.S.modern_class_k3` | `results/loc/section5/mh_predictions.csv` | entry=שים.S | modern_class_k3 | sensitivity |
| 301 | A/B | משלים | `lost.שים.S.expl_modern_class_strong` | `results/loc/section5/mh_predictions.csv` | entry=שים.S | expl_modern_class_strong | exploratory |
| 302 | A/B | משלים | `lost.שים.S.mikra_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=שים.S | mikra_class_k1 | primary |
| 303 | 4,814 | משלים | `mh.סור.C.modern_n_a` | `results/loc/section5/mh_predictions.csv` | entry=סור.C | modern_n_a | primary |
| 304 | 625 | משלים | `mh.סור.C.modern_n_b` | `results/loc/section5/mh_predictions.csv` | entry=סור.C | modern_n_b | primary |
| 305 | A/B | משלים | `mh.סור.C.modern_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=סור.C | modern_class_k1 | primary |
| 306 | A/B | משלים | `lost.סור.C.modern_class_k2` | `results/loc/section5/mh_predictions.csv` | entry=סור.C | modern_class_k2 | sensitivity |
| 307 | A/B | משלים | `lost.סור.C.modern_class_k3` | `results/loc/section5/mh_predictions.csv` | entry=סור.C | modern_class_k3 | sensitivity |
| 308 | A/B | משלים | `lost.סור.C.expl_modern_class_strong` | `results/loc/section5/mh_predictions.csv` | entry=סור.C | expl_modern_class_strong | exploratory |
| 309 | A/B | משלים | `lost.סור.C.mikra_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=סור.C | mikra_class_k1 | primary |
| 310 | 1 | משלים | `mh.נזה.C.modern_n_a` | `results/loc/section5/mh_predictions.csv` | entry=נזה.C | modern_n_a | primary |
| 311 | 0 | משלים | `mh.נזה.C.modern_n_b` | `results/loc/section5/mh_predictions.csv` | entry=נזה.C | modern_n_b | primary |
| 312 | A | משלים | `mh.נזה.C.modern_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=נזה.C | modern_class_k1 | primary |
| 313 | עדות לא מספקת | משלים | `lost.נזה.C.modern_class_k2` | `results/loc/section5/mh_predictions.csv` | entry=נזה.C | modern_class_k2 | sensitivity |
| 314 | עדות לא מספקת | משלים | `lost.נזה.C.modern_class_k3` | `results/loc/section5/mh_predictions.csv` | entry=נזה.C | modern_class_k3 | sensitivity |
| 315 | אין עדות חזקה | משלים | `lost.נזה.C.expl_modern_class_strong` | `results/loc/section5/mh_predictions.csv` | entry=נזה.C | expl_modern_class_strong | exploratory |
| 316 | B | משלים | `lost.נזה.C.mikra_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=נזה.C | mikra_class_k1 | primary |
| 317 | 5,240 | משלים | `mh.ירה.S.modern_n_a` | `results/loc/section5/mh_predictions.csv` | entry=ירה.S | modern_n_a | primary |
| 318 | 412 | משלים | `mh.ירה.S.modern_n_b` | `results/loc/section5/mh_predictions.csv` | entry=ירה.S | modern_n_b | primary |
| 319 | A/B | משלים | `mh.ירה.S.modern_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=ירה.S | modern_class_k1 | primary |
| 320 | A/B | משלים | `lost.ירה.S.modern_class_k2` | `results/loc/section5/mh_predictions.csv` | entry=ירה.S | modern_class_k2 | sensitivity |
| 321 | A/B | משלים | `lost.ירה.S.modern_class_k3` | `results/loc/section5/mh_predictions.csv` | entry=ירה.S | modern_class_k3 | sensitivity |
| 322 | A/B | משלים | `lost.ירה.S.expl_modern_class_strong` | `results/loc/section5/mh_predictions.csv` | entry=ירה.S | expl_modern_class_strong | exploratory |
| 323 | A | משלים | `lost.ירה.S.mikra_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=ירה.S | mikra_class_k1 | primary |
| 324 | 2,312 | משלים | `mh.אסף.S.modern_n_a` | `results/loc/section5/mh_predictions.csv` | entry=אסף.S | modern_n_a | primary |
| 325 | 321 | משלים | `mh.אסף.S.modern_n_b` | `results/loc/section5/mh_predictions.csv` | entry=אסף.S | modern_n_b | primary |
| 326 | A/B | משלים | `mh.אסף.S.modern_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=אסף.S | modern_class_k1 | primary |
| 327 | A/B | משלים | `lost.אסף.S.modern_class_k2` | `results/loc/section5/mh_predictions.csv` | entry=אסף.S | modern_class_k2 | sensitivity |
| 328 | A/B | משלים | `lost.אסף.S.modern_class_k3` | `results/loc/section5/mh_predictions.csv` | entry=אסף.S | modern_class_k3 | sensitivity |
| 329 | A/B | משלים | `lost.אסף.S.expl_modern_class_strong` | `results/loc/section5/mh_predictions.csv` | entry=אסף.S | expl_modern_class_strong | exploratory |
| 330 | A/B | משלים | `lost.אסף.S.mikra_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=אסף.S | mikra_class_k1 | primary |
| 331 | 1,916 | משלים | `mh.חסך.S.modern_n_a` | `results/loc/section5/mh_predictions.csv` | entry=חסך.S | modern_n_a | primary |
| 332 | 275 | משלים | `mh.חסך.S.modern_n_b` | `results/loc/section5/mh_predictions.csv` | entry=חסך.S | modern_n_b | primary |
| 333 | A/B | משלים | `mh.חסך.S.modern_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=חסך.S | modern_class_k1 | primary |
| 334 | A/B | משלים | `lost.חסך.S.modern_class_k2` | `results/loc/section5/mh_predictions.csv` | entry=חסך.S | modern_class_k2 | sensitivity |
| 335 | A/B | משלים | `lost.חסך.S.modern_class_k3` | `results/loc/section5/mh_predictions.csv` | entry=חסך.S | modern_class_k3 | sensitivity |
| 336 | A/B | משלים | `lost.חסך.S.expl_modern_class_strong` | `results/loc/section5/mh_predictions.csv` | entry=חסך.S | expl_modern_class_strong | exploratory |
| 337 | אין מפתח | משלים | `lost.חסך.S.mikra_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=חסך.S | mikra_class_k1 | primary |
| 338 | 2 | משלים | `mh.חשך.S.modern_n_a` | `results/loc/section5/mh_predictions.csv` | entry=חשך.S | modern_n_a | primary |
| 339 | 2 | משלים | `mh.חשך.S.modern_n_b` | `results/loc/section5/mh_predictions.csv` | entry=חשך.S | modern_n_b | primary |
| 340 | A/B | משלים | `mh.חשך.S.modern_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=חשך.S | modern_class_k1 | primary |
| 341 | A/B | משלים | `lost.חשך.S.modern_class_k2` | `results/loc/section5/mh_predictions.csv` | entry=חשך.S | modern_class_k2 | sensitivity |
| 342 | עדות לא מספקת | משלים | `lost.חשך.S.modern_class_k3` | `results/loc/section5/mh_predictions.csv` | entry=חשך.S | modern_class_k3 | sensitivity |
| 343 | A/B | משלים | `lost.חשך.S.expl_modern_class_strong` | `results/loc/section5/mh_predictions.csv` | entry=חשך.S | expl_modern_class_strong | exploratory |
| 344 | A | משלים | `lost.חשך.S.mikra_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=חשך.S | mikra_class_k1 | primary |
| 345 | 500 | משלים | `mh.גזל.S.modern_n_a` | `results/loc/section5/mh_predictions.csv` | entry=גזל.S | modern_n_a | primary |
| 346 | 194 | משלים | `mh.גזל.S.modern_n_b` | `results/loc/section5/mh_predictions.csv` | entry=גזל.S | modern_n_b | primary |
| 347 | A/B | משלים | `mh.גזל.S.modern_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=גזל.S | modern_class_k1 | primary |
| 348 | A/B | משלים | `lost.גזל.S.modern_class_k2` | `results/loc/section5/mh_predictions.csv` | entry=גזל.S | modern_class_k2 | sensitivity |
| 349 | A/B | משלים | `lost.גזל.S.modern_class_k3` | `results/loc/section5/mh_predictions.csv` | entry=גזל.S | modern_class_k3 | sensitivity |
| 350 | A/B | משלים | `lost.גזל.S.expl_modern_class_strong` | `results/loc/section5/mh_predictions.csv` | entry=גזל.S | expl_modern_class_strong | exploratory |
| 351 | A/B | משלים | `lost.גזל.S.mikra_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=גזל.S | mikra_class_k1 | primary |
| 352 | 92 | משלים | `mh.מחה.S.modern_n_a` | `results/loc/section5/mh_predictions.csv` | entry=מחה.S | modern_n_a | primary |
| 353 | 17 | משלים | `mh.מחה.S.modern_n_b` | `results/loc/section5/mh_predictions.csv` | entry=מחה.S | modern_n_b | primary |
| 354 | A/B | משלים | `mh.מחה.S.modern_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=מחה.S | modern_class_k1 | primary |
| 355 | A/B | משלים | `lost.מחה.S.modern_class_k2` | `results/loc/section5/mh_predictions.csv` | entry=מחה.S | modern_class_k2 | sensitivity |
| 356 | A/B | משלים | `lost.מחה.S.modern_class_k3` | `results/loc/section5/mh_predictions.csv` | entry=מחה.S | modern_class_k3 | sensitivity |
| 357 | A/B | משלים | `lost.מחה.S.expl_modern_class_strong` | `results/loc/section5/mh_predictions.csv` | entry=מחה.S | expl_modern_class_strong | exploratory |
| 358 | A/B | משלים | `lost.מחה.S.mikra_class_k1` | `results/loc/section5/mh_predictions.csv` | entry=מחה.S | mikra_class_k1 | primary |
| 359 | 18 | משלים | `expl.counterexamples_single_instance_frame.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=identity_m, measure=counterexamples_single_instance_frame | mikra_n | exploratory |
| 360 | 131 | משלים | `expl.strong_decided_keys.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=strong_first, measure=strong_decided_keys | mikra_n | exploratory |
| 361 | 416 | משלים | `expl.strong_decided_keys.modern.n` | `results/loc/section5/cross_period_wide.csv` | section=strong_first, measure=strong_decided_keys | modern_n | exploratory |
| 362 | 0.313 | משלים | `expl.agree_all_rules_on_strong_decided.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=strong_first, measure=agree_all_rules_on_strong_decided | mikra_value | exploratory |
| 363 | 0.382 | משלים | `expl.agree_strong_on_strong_decided.mikra.share` | `results/loc/section5/cross_period_wide.csv` | section=strong_first, measure=agree_strong_on_strong_decided | mikra_value | exploratory |
| 364 | 0.370 | משלים | `expl.agree_all_rules_on_strong_decided.modern.share` | `results/loc/section5/cross_period_wide.csv` | section=strong_first, measure=agree_all_rules_on_strong_decided | modern_value | exploratory |
| 365 | 0.409 | משלים | `expl.agree_strong_on_strong_decided.modern.share` | `results/loc/section5/cross_period_wide.csv` | section=strong_first, measure=agree_strong_on_strong_decided | modern_value | exploratory |
| 366 | 98 | משלים | `expl.contrary_to_paper_keys.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=strong_first, measure=contrary_to_paper_keys | mikra_n | exploratory |
| 367 | 33 | משלים | `expl.contrary_weak_only.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=strong_first, measure=contrary_weak_only | mikra_n | exploratory |
| 368 | 39 | משלים | `expl.contrary_single_instance.mikra.n` | `results/loc/section5/cross_period_wide.csv` | section=strong_first, measure=contrary_single_instance | mikra_n | exploratory |

**מספרים שצוטטו מן המאמר** (נבדקו מול המאמר):

| הערך | עמוד במאמר |
|---|---|
| 177 | 3 |
| 10% | 13 |
| 15% | 13 |
| 3 | 13 |
| 37 | 13 |
| 38 | 13 |
| 40% | 13 |
| 45 | 13 |
| 7 | 13 |
| 95 | 13 |
| 15 | 22 |
| 40% | 22 |
| 31 | 23 |
| 70% | 23 |
| 13 | 30 |
<!-- APPENDIX-A END -->

## נ4 שחזור

- **הטבלאות:** `results/loc/section5/` – הפלט של הרצת הסטטיסטיקה המרכזית (`loc section5 run`) על פלטי המערכת הקפואה בחמשת המאגרים. הקובץ `README.md` שם מתאר כל טבלה ואת תוויות המעמד.
- **האיורים:** `results/loc/section5_figures/`, מופקים בפקודה `uv run python scripts/section5_figures.py` מתוך הטבלאות בלבד. הקובץ `manifest.json` מתעד את הגיבובים (sha256) של הקלטים, הפלטים והסקריפט, ושתי הרצות נותנות קבצים זהים.
- **מפת הראיות:** `uv run python scripts/section5_evidence.py` מחשב כל ערך שהפרק וקובץ זה מצטטים, עם מקורו, לתוך `results/loc/section5_figures/evidence_map.csv`. ארבעה קובצי סיכום מצרפיים, שהיו רק בתיקיית הנתונים המקומית, הועתקו כמות שהם ל-`evidence_sources/` (רק ספירות ושיעורים).
- **בקרת המספרים:** `uv run python scripts/section5_qc.py` משווה כל מספר מתויג בפרק ובקובץ זה למפת הראיות, ובונה מחדש את טבלת העקיבות (נ3).

</div>
