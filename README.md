# soup

![soup](assets/banner.png)

**Live page:** https://onyx.testnets.gno.land/r/g1g4q9qpw3rnz5vrvxn2pdltyd0k99jgj3qg8a6a/soup/v1  
**Demo video (54 s):** [assets/demo.mp4](assets/demo.mp4)

A message safety check for Gno apps.

Before your app (a board, a chat, a comment box) stores a message, ask soup three things:

- **Is it toxic?** Profanity, insults, threats.
- **Does it leak a secret?** A password, PIN or one-time code, wallet seed words, a private key, an e-mail address, a phone or ID number (7 or more digits), an IBAN, a wallet address.
- **What is its flavor?** One of five tones, with a confidence from 0 to 100.

soup stores nothing and writes nothing. It is a pure package (`/p/`), so any realm can import it. The flavor model is a small neural network. Its weights are constants inside the package.

## Packages

| Path | What |
|---|---|
| `gno.land/p/g1g4q9qpw3rnz5vrvxn2pdltyd0k99jgj3qg8a6a/soup/v0` | the checks (import this) |
| `gno.land/r/g1g4q9qpw3rnz5vrvxn2pdltyd0k99jgj3qg8a6a/soup/v1` | a read-only page: version and a free "try it" |

Published on the Onyx test network (`onyx-1`) under this address.

## API

```go
// All three checks at once.
func Check(text string) (toxic, secret, flavor string, confidence int)

func Toxic(text string) string            // "", "profanity", "insult", "threat"
func Secret(text string) string           // "", "password", "code", "seed_phrase", "private_key",
                                          //     "email", "number", "iban", "wallet_address"
func Flavor(text string) (string, int)    // "sweet", "bitter", "sour", "salty", "spicy"; 0-100
func Safe(text string) bool               // not toxic and no secret
func Clean(text string) (string, []string) // replace personal details with neutral words (Turkish)

const Version = "0.1.0"
```

Flavors:

| flavor | meaning |
|---|---|
| sweet | funny, cute |
| bitter | harsh, sarcastic |
| sour | grumpy, a complaint |
| salty | sad, heavy |
| spicy | absurd, nonsense |

Only the first 2000 bytes of a text are checked.

## Use it from your realm

```go
package myboard

import "gno.land/p/g1g4q9qpw3rnz5vrvxn2pdltyd0k99jgj3qg8a6a/soup/v0"

func Post(cur realm, text string) {
	toxic, secret, flavor, confidence := soup.Check(text)
	if toxic != "" {
		panic("not posted: " + toxic)
	}
	if secret != "" {
		panic("not posted: looks like a " + secret)
	}
	// store text, and flavor/confidence if you want to show the tone
	_ = flavor
	_ = confidence
}
```

`Check` is a plain function call inside your transaction. It costs a little of your gas and changes no state.

## Check before you send (recommended)

When `Post` rejects a message, the message is **still public**. It is inside the transaction, and the transaction is in a block. So check first, then send.

The realm page answers without a transaction:

```
gnokey query vm/qrender -data "gno.land/r/g1g4q9qpw3rnz5vrvxn2pdltyd0k99jgj3qg8a6a/soup/v1:check/my password is hunter2" -remote <rpc>
```

In a browser, add `:check/<text>` to the realm page address. The page shows the result, not your text. Nothing is stored. The query still travels to the node you ask.

## How it works

- **Secrets:** keyword lists in 10 languages (Turkish, English, Spanish, French, German, Portuguese, Italian, Dutch, Russian, Arabic). A password keyword only counts when a value follows it. "my password is hunter2" is caught; "forgot my password" is not. Digits written as letters (`p4ssw0rd`) are folded back.
- **Toxic:** a word list, mostly Turkish. It also catches spaced-out letters (`s.a.l.a.k`), stretched letters (`salaaak`), and writing without Turkish letters (`serefsiz`).
- **Flavor:** one layer, 2048 hashed buckets to 5 outputs, tanh, then softmax. Inputs are words, 4- and 5-letter stems, and letter triples. Only the buckets a sentence uses are read from the weight string.

## Limits

- Lists are not complete, and the flavor model was trained on Turkish sentences. Treat the result as a filter, not a judge.
- Twelve seed words separated only by spaces are not caught. A list with commas or numbers is caught.
- `Clean` is tuned for Turkish: it knows Turkish city and first-name lists and case suffixes.
- Everything is deterministic: the same text always gives the same answer.

## Feed the soup

soup gets better with every language and every word list. You can help:

- add the profanity, insult or threat words people use in your language,
- add the words for "password", "PIN" or "seed phrase" in your language,
- add flavor examples, or a test case soup got wrong.

Open a pull request. Accepted changes ship in the next version on chain.

## Tests

```
gno test ./p/soup/ -v
gno test ./r/soup/ -v
```

## Rebuilding the weights

```
python tools/make_weights.py model.json examples.txt
```

This writes `p/soup/weights.gno` and `p/soup/flavor_expected_test.gno`. The test file checks that the Gno model gives the same flavor as the reference model.
