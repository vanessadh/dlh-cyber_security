# Buffer Overflow Attacks: How They Work, Why They Matter, and How to Stop Them

*A technical primer by Vanessa Al Daham · Digital Learning Hub, Luxembourg*

![Diagram comparing a normal stack frame with an overflowed stack frame, showing how oversized input overwrites the saved frame pointer and return address](buffer_overflow_diagram.png)

*Figure 1 — Oversized input spills past a fixed-size buffer and overwrites the saved frame pointer and return address.*

Buffer overflows are one of the oldest vulnerability classes in computing, yet they remain among the most dangerous and most exploited. They have powered internet-wide worms, leaked the private keys of major websites, and handed attackers full control of servers and workstations. This post explains what a buffer overflow is, how it happens at the level of memory, how an attacker turns one into code execution, the historic attacks that made the class infamous, and the defenses that modern software relies on to shut it down.

## 1. What is a buffer overflow, and why does it matter?

A **buffer** is a fixed-size block of memory that a program sets aside to hold data — for example, a `char` array declared to store 16 bytes of user input. A **buffer overflow** occurs when a program writes more data into that buffer than it was sized to hold. The extra bytes do not simply disappear: they spill into whatever memory sits next to the buffer, overwriting it.

This matters because, in languages like C and C++, the programmer is responsible for bounds checking and the language does not enforce it. A single missing length check can let untrusted input rewrite critical parts of a program's memory. Out-of-bounds writes consistently rank at the very top of industry vulnerability lists (for example MITRE's CWE-787, "Out-of-bounds Write," which has repeatedly been the number-one weakness in the CWE Top 25).

**Potential consequences of a buffer overflow attack include:**

- **Denial of service:** the corrupted memory crashes the program or the whole system.
- **Data corruption:** adjacent variables, flags, or records are silently changed, producing wrong results or bypassed checks (for example flipping an "isAdmin" flag).
- **Information disclosure:** the flaw lets an attacker read memory they should never see — passwords, session tokens, or cryptographic keys.
- **Arbitrary code execution:** the attacker redirects the program to run code of their choosing.
- **Privilege escalation and full compromise:** if the vulnerable program runs with high privileges, the attacker inherits them, potentially taking over the machine.
- **Self-propagating worms:** an exploit that needs no user interaction can be scripted to spread automatically from host to host.

## 2. How buffer overflows occur

To understand overflows you need a mental model of how a running program lays out memory. Two regions matter most:

- The **stack**, which stores local variables, function arguments, the saved frame pointer, and — crucially — the **return address** that tells the CPU where to continue once the current function finishes. On most architectures the stack grows from high addresses toward low addresses.
- The **heap**, which stores memory allocated dynamically at runtime (for example with `malloc`), along with bookkeeping metadata that the allocator uses to track chunks.

When a function copies input into a local buffer without checking its length, and the input is larger than the buffer, the write keeps going past the end of the buffer into neighbouring memory. On the stack, those neighbours are exactly the saved frame pointer and the return address (see Figure 1). On the heap, the overflow corrupts adjacent allocated objects or the allocator's metadata.

The usual culprits are standard library functions that copy data *without* a length limit, trusting the input to be well-behaved:

- `gets()` — reads a line with no bound at all (so dangerous it was removed from the C standard).
- `strcpy()` and `strcat()` — copy or append until a null terminator, however far away it is.
- `sprintf()` — formats into a buffer with no size argument.
- `memcpy()` / `read()` used with a length derived from attacker-controlled data.

The result is **memory corruption**: data structures that the program assumed were intact are now attacker-controlled. Whether that becomes a crash or a full takeover depends on *what* got overwritten and whether the attacker can control the overwritten value precisely.

## 3. A simplified example of exploitation

Consider this deliberately vulnerable C function:

```c
void vulnerable(void)
{
    char buffer[64];        /* room for 64 bytes            */
    gets(buffer);           /* reads input with NO limit    */
    printf("You typed: %s\n", buffer);
}                           /* on return, CPU jumps to the
                               saved return address          */
```

Here is the idea, step by step — conceptually, without a working weaponized payload:

1. The function reserves 64 bytes on the stack for `buffer`. Just "above" it (at higher addresses) sit the saved frame pointer and the return address.
2. Because `gets()` imposes no limit, an attacker can supply far more than 64 bytes.
3. The first 64 bytes fill the buffer. The next bytes overwrite the saved frame pointer, and the bytes after that overwrite the **return address**.
4. When `vulnerable()` finishes, the CPU reads that return address to know where to continue — but it now holds a value the attacker placed there, so execution jumps wherever the attacker pointed it.

A classic teaching demonstration makes the control obvious without any malware: feed the program a long run of the letter "A" (byte `0x41`). The program crashes, and a debugger shows the instruction pointer sitting at `0x4141...` — proof that the attacker now controls where the CPU goes next. Turning that control into useful execution historically meant placing machine code ("shellcode") in the buffer and pointing the return address back at it; on modern systems, attackers instead chain together code already present in the program (techniques known as return-to-libc and return-oriented programming) to work around defenses. The foundational public write-up of this technique is Aleph One's 1996 article "Smashing the Stack for Fun and Profit," still the standard reference for how stack overflows become code execution.

> **Note:** the snippet above is intentionally broken and is shown only to illustrate the mechanism. The goal here is understanding and defense, not building a working exploit.

## 4. Historical significance: worms, leaks, and lessons

Buffer overflows are not a theoretical concern — they have driven some of the most consequential security incidents in history.

**The Morris Worm (1988).** One of the first worms to spread across the early internet, written by graduate student Robert Tappan Morris. Among its infection methods was a buffer overflow in the Unix `fingerd` daemon, which used the unbounded `gets()` function. The worm infected an estimated several thousand machines — a large fraction of the internet at the time — causing widespread slowdowns. Its fallout led to the creation of the first Computer Emergency Response Team (CERT) and produced the first felony conviction under the U.S. Computer Fraud and Abuse Act. It put buffer overflows on the map as a serious, real-world threat.

**Code Red (2001).** A worm that exploited a buffer overflow in Microsoft IIS web servers, defacing pages and launching denial-of-service attacks, infecting hundreds of thousands of servers within days.

**SQL Slammer (2003).** Exploiting a buffer overflow in Microsoft SQL Server, Slammer became the fastest-spreading worm ever recorded, roughly doubling the number of infected hosts every 8.5 seconds and congesting large parts of the internet within minutes — all from a single 376-byte packet.

**Heartbleed (2014, CVE-2014-0160).** A flaw in the OpenSSL library's TLS "heartbeat" feature. Technically it was a buffer *over-read* rather than a classic overflow write: a missing bounds check let an attacker ask the server to return far more data than it should, leaking up to 64 KB of adjacent memory per request — which could include private keys, usernames, and passwords. It is included here because it shares the exact root cause of the whole class: **missing bounds checking on a memory operation**. Heartbleed affected a huge portion of secure websites and forced a global scramble to patch servers and rotate keys.

Across three decades, the recurring lesson is the same: a single unchecked memory operation in widely deployed software can cascade into an internet-scale event.

## 5. Practical methods to reduce buffer overflow risk

No single control is enough; modern defense layers several together ("defense in depth").

**Write safer code:**

- Replace unbounded functions with length-limited equivalents: `fgets()` instead of `gets()`; `strncpy()` / `strlcpy()` instead of `strcpy()`; `snprintf()` instead of `sprintf()`.
- Validate and bound the length of all untrusted input before copying it.
- Always track buffer sizes explicitly and never derive a copy length from attacker-controlled data without checking it.

**Use compiler and operating-system protections:**

- **Stack canaries** (`-fstack-protector`): a secret guard value placed before the return address; if an overflow changes it, the program aborts instead of returning into attacker data.
- **Non-executable memory / DEP / NX bit:** marks the stack and heap as non-executable, so injected shellcode cannot simply run.
- **Address Space Layout Randomization (ASLR):** randomizes memory addresses each run, so attackers cannot reliably predict where to jump.
- **FORTIFY_SOURCE and RELRO:** compiler/linker hardening that adds extra bounds checks and locks down relocation data.

**Test and analyze:**

- **Static analysis** tools flag dangerous functions and unchecked copies before code ships.
- **Dynamic analysis** such as AddressSanitizer (ASan) and Valgrind detects out-of-bounds accesses at runtime.
- **Fuzzing** feeds large volumes of malformed input to surface crashes and overflows automatically.

**Choose memory-safe languages where possible:** languages such as Rust, Go, Java, C#, and Python perform automatic bounds checking and manage memory for you, eliminating most classic buffer overflows by design. For new projects where performance and safety both matter, Rust in particular is increasingly chosen as a C/C++ replacement.

**Keep software patched:** many overflow exploits target known, already-fixed vulnerabilities. Prompt patching closes that window.

## Conclusion

Buffer overflows persist because they sit at the intersection of how computers manage memory and how much we trust input. The mechanism is simple — write past the end of a buffer — but the impact ranges from a crash to a full system takeover, and history shows the damage can reach internet scale. The good news is that the class is now well understood and highly defensible: safe coding practices, compiler and OS hardening, rigorous testing, and memory-safe languages together make exploitation far harder than it was in 1988. Understanding how overflows work is the first step toward writing and running software that attackers cannot so easily break.

## References and further reading

- Aleph One, "Smashing the Stack for Fun and Profit," *Phrack* 49 (1996).
- MITRE, CWE-787: Out-of-bounds Write; CWE-120: Classic Buffer Overflow.
- OWASP, "Buffer Overflow" and "Buffer Overflow Attack" entries.
- CERT/CC advisories on the Morris Worm; Spafford, "The Internet Worm Program: An Analysis" (1989).
- CVE-2014-0160 (Heartbleed); heartbleed.com overview.
- US-CERT / Microsoft advisories on Code Red (MS01-033) and SQL Slammer (MS02-039).

---

*Written for educational purposes as part of the Digital Learning Hub cybersecurity curriculum.*
