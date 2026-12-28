"""Generate a second, more varied workload using a repeatable random seed."""
import random


def names(n):
    rng = random.Random(948326)
    subjects = ("Lighthouse Lake Lab Sketch Glacier Coast Poster Pines Forest Screen Bridge Trail "
                "Studio Field Notebook Cover Meadow Sparrow Parcel Draft Route Render Sunrise "
                "Winter Ochre Movie Frame").split()
    effects = ("candid golden Wide cropped bright ice rain sunset quiet orange cinematic small "
               "contrast test new final sample edit flat").split()
    exts = "md csv json psd txt png mov mp4 ts jpg swift pdf c webp svg html".split()
    for i in range(n):
        tokens = [rng.choice(subjects), rng.choice(effects), str(i), rng.choice(subjects),
                  f"v{rng.randrange(1, 21)}"]
        rng.shuffle(tokens)
        separator = rng.choice([" ", "_", "-", "."])
        # Keep the unique number even when truncating a filename.
        end = rng.randrange(tokens.index(str(i)) + 1, 6)
        yield separator.join(tokens[:end]) + "." + rng.choice(exts)


def queries(n):
    rng = random.Random(10383)
    sample = rng.sample(list(names(n)), 80)
    terms = ["s", "sk", "ske", "sket", "sketch", "g", "gl", "gla", "glac", "glaci", "glacie",
             "glacier", "light", "scape", "re", "coast", "en", "jpg", "movie", "draft", "sun",
             "render", "pdf", "test", "tif", "nothingfound"]
    for name in sample:
        words = "".join(c if c.isalnum() else " " for c in name).split()
        word = rng.choice(words)
        terms.append(word[:rng.randint(2, len(word) + 1)].lower())
    return list(dict.fromkeys(terms))
