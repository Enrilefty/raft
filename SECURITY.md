# Security

Please don't open a public issue for a security problem.

Report it privately instead: open the [Security tab](https://github.com/Sanjays2402/raft/security/advisories/new) and choose "Report a vulnerability". Only the maintainer can see it.

Helpful to include:

- what someone could do with it
- the steps to reproduce it, with made-up data
- the version or commit you tested

Data that is lost or changed without permission, or a message that can crash a node, counts as a security problem too. The TCP transport has no encryption or authentication, so only use it on a trusted network.

Only the newest version on `main` gets fixes.
