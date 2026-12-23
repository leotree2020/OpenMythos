SANDBOX：不是证据

# exam_v1 sample questions (DEV)

Two questions per type and step count (the first generic and the first proprietary one of each cell), 18 in all. For each: the question as in prompt (a), the correct answer, the manual sections of the rules used, and the reasoning steps. Everything is fictional.

## LAYER-001 - LAYER, 1 step, generic

```
An enterprise (internal domain falmexo.example, site network 192.0.2.64/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), router (site router and tunnel endpoint), dns (DNS resolver), idp (identity provider (single sign-on)), directory (directory and user groups), agent (endpoint agent), logs (log forwarding).
Relevant settings:
- gateway.connector_port = p3
- uplink.port_speed = 10g
- uplink.media = fiber_lr
- uplink.frame_mtu = 9000
- router.wan_speed = 100m
- idp.name_id = principal_name
- idp.assertion_ttl = 3600s
- directory.sync_interval = 1h
Only the relevant settings are listed; every setting that is not listed is set correctly. Exactly one misconfiguration exists, and it is among the listed settings.
Observation: the uplink link-state check fails with this message: "link flaps or stays down; the two ends do not settle on a common speed". These checks pass: name resolution check; directory synchronization check. No other checks were run.
Question: at which OSI layer is the misconfiguration that causes this failure?
A. Layer 1
B. Layer 2
C. Layer 3
D. Layer 4
E. Layer 5
F. Layer 6
G. Layer 7
Answer with the letter of the correct option only.
```

Correct answer: **A** (Layer 1)

Rules used:

```
VQ-R001 - Speed setting on both ends of the uplink
Category: generic. OSI layer: 1. Systems: uplink, router. Kind: configuration rule.
Rule: router.wan_speed must have the same value as uplink.port_speed. Both ends of a link must be set the same way: the same fixed speed on both, or autonegotiation on both.
If violated: the uplink link-state check fails with: "link flaps or stays down; the two ends do not settle on a common speed". The misconfiguration is counted as an OSI layer 1 fault.
```

Reasoning:

1. VQ-R001: the listed settings violate this rule (uplink.port_speed = 10g, router.wan_speed = 100m; allowed for router.wan_speed here: 10g), which breaks the uplink link-state check. It is a layer 1 rule, so the misconfiguration is at layer 1.

## LAYER-004 - LAYER, 1 step, proprietary

```
An enterprise (internal domain wilforq.example, site network 192.0.2.64/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), firewall (perimeter firewall), dns (DNS resolver), tls (TLS inspection and certificates), directory (directory and user groups), logs (log forwarding).
Relevant settings:
- gateway.connector_port = p2
- uplink.port_speed = 10g
- firewall.tunnel_permit = ip_proto_50
- dns.pac_host_record = custom_name
- tls.inspection = bypass_list
- directory.user_key = employee_no
- logs.compression = gzip
- logs.ack_mode = batch_ack
Only the relevant settings are listed; every setting that is not listed is set correctly. Exactly one misconfiguration exists, and it is among the listed settings.
Observation: the uplink link-state check fails with this message: "VQ-2950 'line rate not offered on this connector port'". These checks pass: relay session check; web access check through the gateway; log delivery check. No other checks were run.
Question: at which OSI layer is the misconfiguration that causes this failure?
A. Layer 1
B. Layer 2
C. Layer 3
D. Layer 4
E. Layer 5
F. Layer 6
G. Layer 7
Answer with the letter of the correct option only.
```

Correct answer: **A** (Layer 1)

Rules used:

```
VQ-R005 - Connector port class and uplink speed
Category: proprietary. OSI layer: 1. Systems: gateway, uplink. Kind: configuration rule.
Rule: If gateway.connector_port is p1, uplink.port_speed must be 100m or 1g; if gateway.connector_port is p2, uplink.port_speed must be 1g; if gateway.connector_port is p3, uplink.port_speed must be 1g or 10g; if gateway.connector_port is p4, uplink.port_speed must be 10g. Each port class of the Velquor Gate connector offers only certain line rates and never negotiates.
If violated: the uplink link-state check fails with: "VQ-2950 'line rate not offered on this connector port'". The misconfiguration is counted as an OSI layer 1 fault.
```

Reasoning:

1. VQ-R005: the listed settings violate this rule (gateway.connector_port = p2, uplink.port_speed = 10g; allowed for uplink.port_speed here: 1g), which breaks the uplink link-state check. It is a layer 1 rule, so the misconfiguration is at layer 1.

## LAYER-041 - LAYER, 2 steps, generic

```
An enterprise (internal domain pelstey.example, site network 192.0.2.64/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), router (site router and tunnel endpoint), firewall (perimeter firewall), dns (DNS resolver), proxy (web proxy and PAC), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), directory (directory and user groups), agent (endpoint agent), logs (log forwarding).
Relevant settings:
- gateway.log_stream = s_line
- uplink.media = dac
- router.wan_media = fiber_lr
- router.route_mode = policy_route
- firewall.mss_clamp = 1436
- dns.pac_host_record = custom_name
- idp.signing_alg = rsa_sha512
- agent.session_mode = mux
- logs.transport = vq_stream_9143
Only the relevant settings are listed; every setting that is not listed is set correctly. Exactly one misconfiguration exists, and it is among the listed settings.
Observation: the uplink frame-exchange check fails with this message: "no frames are exchanged on the uplink: the port has no usable carrier". These checks pass: TLS inspection trust check; single sign-on check; directory synchronization check. No other checks were run.
Question: at which OSI layer is the misconfiguration that causes this failure?
A. Layer 1
B. Layer 2
C. Layer 3
D. Layer 4
E. Layer 5
F. Layer 6
G. Layer 7
Answer with the letter of the correct option only.
```

Correct answer: **A** (Layer 1)

Rules used:

```
VQ-R003 - Same medium on both ends of the uplink
Category: generic. OSI layer: 1. Systems: uplink, router. Kind: configuration rule.
Rule: router.wan_media must have the same value as uplink.media. The two ends of a link must use the same physical medium and optics.
If violated: the uplink link-state check fails with: "link down; no signal is detected on the port". The misconfiguration is counted as an OSI layer 1 fault.
```

```
VQ-R010 - Frames need a working link
Category: generic. OSI layer: 2. Systems: uplink, router. Kind: knock-on rule.
Rule: The uplink frame-exchange check fails whenever the uplink link-state check is failing, whatever broke it. Frame exchange on the uplink depends on the physical link.
Symptom: the uplink frame-exchange check fails with: "no frames are exchanged on the uplink: the port has no usable carrier". This symptom appears at OSI layer 2, but the root cause is the misconfiguration that broke the uplink link-state check, and the fault is counted at that misconfiguration's own layer.
```

Reasoning:

1. VQ-R010: a failing uplink frame-exchange check with this message is the knock-on symptom of this rule, so the uplink link-state check must be failing.
2. VQ-R003: the listed settings violate this rule (uplink.media = dac, router.wan_media = fiber_lr; allowed for router.wan_media here: dac), which breaks the uplink link-state check. It is a layer 1 rule, so the misconfiguration is at layer 1.

## LAYER-043 - LAYER, 2 steps, proprietary

```
An enterprise (internal domain pelholt.example, site network 198.51.100.64/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), router (site router and tunnel endpoint), firewall (perimeter firewall), dns (DNS resolver), proxy (web proxy and PAC), ntp (time synchronization), directory (directory and user groups), agent (endpoint agent).
Relevant settings:
- gateway.connector_port = p1
- uplink.port_speed = auto
- router.peer_route = static_via_wan
- firewall.relay_prefix = 203.0.113.128/26
- firewall.state_timeout = 3600s
- firewall.mss_clamp = 1360
- dns.dnssec_validation = off
- proxy.pac_delivery = wpad_dhcp
- directory.group_scope = flat
Only the relevant settings are listed; every setting that is not listed is set correctly. Exactly one misconfiguration exists, and it is among the listed settings.
Observation: the uplink frame-exchange check fails with this message: "no frames are exchanged on the uplink: the port has no usable carrier". These checks pass: directory synchronization check; group policy assignment check. No other checks were run.
Question: at which OSI layer is the misconfiguration that causes this failure?
A. Layer 1
B. Layer 2
C. Layer 3
D. Layer 4
E. Layer 5
F. Layer 6
G. Layer 7
Answer with the letter of the correct option only.
```

Correct answer: **A** (Layer 1)

Rules used:

```
VQ-R005 - Connector port class and uplink speed
Category: proprietary. OSI layer: 1. Systems: gateway, uplink. Kind: configuration rule.
Rule: If gateway.connector_port is p1, uplink.port_speed must be 100m or 1g; if gateway.connector_port is p2, uplink.port_speed must be 1g; if gateway.connector_port is p3, uplink.port_speed must be 1g or 10g; if gateway.connector_port is p4, uplink.port_speed must be 10g. Each port class of the Velquor Gate connector offers only certain line rates and never negotiates.
If violated: the uplink link-state check fails with: "VQ-2950 'line rate not offered on this connector port'". The misconfiguration is counted as an OSI layer 1 fault.
```

```
VQ-R010 - Frames need a working link
Category: generic. OSI layer: 2. Systems: uplink, router. Kind: knock-on rule.
Rule: The uplink frame-exchange check fails whenever the uplink link-state check is failing, whatever broke it. Frame exchange on the uplink depends on the physical link.
Symptom: the uplink frame-exchange check fails with: "no frames are exchanged on the uplink: the port has no usable carrier". This symptom appears at OSI layer 2, but the root cause is the misconfiguration that broke the uplink link-state check, and the fault is counted at that misconfiguration's own layer.
```

Reasoning:

1. VQ-R010: a failing uplink frame-exchange check with this message is the knock-on symptom of this rule, so the uplink link-state check must be failing.
2. VQ-R005: the listed settings violate this rule (gateway.connector_port = p1, uplink.port_speed = auto; allowed for uplink.port_speed here: 100m or 1g), which breaks the uplink link-state check. It is a layer 1 rule, so the misconfiguration is at layer 1.

## LAYER-081 - LAYER, 3 steps, generic

```
An enterprise (internal domain brenwyth.example, site network 192.0.2.192/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), router (site router and tunnel endpoint), dns (DNS resolver), proxy (web proxy and PAC), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), directory (directory and user groups), logs (log forwarding).
Relevant settings:
- gateway.relay_lane = slate
- uplink.port_speed = 10g
- uplink.duplex = half
- router.wan_duplex = full
- router.wan_tagging = dot1ad_double
- dns.resolver_mode = forward_to_gateway
- proxy.user_header_attr = email
- tls.inspection = selective
Only the relevant settings are listed; every setting that is not listed is set correctly. Exactly one misconfiguration exists, and it is among the listed settings.
Observation: the IP path check to the relay address fails with this message: "the next hop does not answer address resolution, so no IP packet leaves the site". These checks pass: TLS inspection trust check; directory synchronization check. No other checks were run.
Question: at which OSI layer is the misconfiguration that causes this failure?
A. Layer 1
B. Layer 2
C. Layer 3
D. Layer 4
E. Layer 5
F. Layer 6
G. Layer 7
Answer with the letter of the correct option only.
```

Correct answer: **A** (Layer 1)

Rules used:

```
VQ-R002 - Duplex setting on both ends of the uplink
Category: generic. OSI layer: 1. Systems: uplink, router. Kind: configuration rule.
Rule: If uplink.duplex is full, router.wan_duplex must be full; if uplink.duplex is half, router.wan_duplex must be half or auto; if uplink.duplex is auto, router.wan_duplex must be auto or half. An end that negotiates falls back to half duplex when the other end is fixed, so a fixed full-duplex end facing anything but a fixed full-duplex end is a duplex mismatch.
If violated: the uplink link-state check fails with: "link is up, but late collisions and checksum errors keep climbing and throughput collapses under load". The misconfiguration is counted as an OSI layer 1 fault.
```

```
VQ-R010 - Frames need a working link
Category: generic. OSI layer: 2. Systems: uplink, router. Kind: knock-on rule.
Rule: The uplink frame-exchange check fails whenever the uplink link-state check is failing, whatever broke it. Frame exchange on the uplink depends on the physical link.
Symptom: the uplink frame-exchange check fails with: "no frames are exchanged on the uplink: the port has no usable carrier". This symptom appears at OSI layer 2, but the root cause is the misconfiguration that broke the uplink link-state check, and the fault is counted at that misconfiguration's own layer.
```

```
VQ-R019 - IP needs working frame exchange
Category: generic. OSI layer: 3. Systems: uplink, router. Kind: knock-on rule.
Rule: The IP path check to the relay address fails whenever the uplink frame-exchange check is failing, whatever broke it. The IP path depends on frame exchange with the next hop.
Symptom: the IP path check to the relay address fails with: "the next hop does not answer address resolution, so no IP packet leaves the site". This symptom appears at OSI layer 3, but the root cause is the misconfiguration that broke the uplink frame-exchange check, and the fault is counted at that misconfiguration's own layer.
```

Reasoning:

1. VQ-R019: a failing IP path check to the relay address with this message is the knock-on symptom of this rule, so the uplink frame-exchange check must be failing.
2. VQ-R010: a failing uplink frame-exchange check with this message is the knock-on symptom of this rule, so the uplink link-state check must be failing.
3. VQ-R002: the listed settings violate this rule (uplink.duplex = half, router.wan_duplex = full; allowed for router.wan_duplex here: half or auto), which breaks the uplink link-state check. It is a layer 1 rule, so the misconfiguration is at layer 1.

## LAYER-084 - LAYER, 3 steps, proprietary

```
An enterprise (internal domain dunholt.example, site network 192.0.2.192/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), router (site router and tunnel endpoint), dns (DNS resolver), proxy (web proxy and PAC), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), ntp (time synchronization), directory (directory and user groups), agent (endpoint agent), logs (log forwarding).
Relevant settings:
- gateway.connector_port = p1
- uplink.media = fiber_sr
- uplink.frame_mtu = 1600
- router.peer_route = none
- tls.inspection = bypass_list
- idp.name_id = employee_no
- directory.charset = utf16
- agent.enroll_mode = cert
- agent.identity_attr = employee_no
- logs.time_field = local
Only the relevant settings are listed; every setting that is not listed is set correctly. Exactly one misconfiguration exists, and it is among the listed settings.
Observation: the IP path check to the relay address fails with this message: "the next hop does not answer address resolution, so no IP packet leaves the site". These checks pass: single sign-on check. No other checks were run.
Question: at which OSI layer is the misconfiguration that causes this failure?
A. Layer 1
B. Layer 2
C. Layer 3
D. Layer 4
E. Layer 5
F. Layer 6
G. Layer 7
Answer with the letter of the correct option only.
```

Correct answer: **A** (Layer 1)

Rules used:

```
VQ-R004 - Connector port class and uplink medium
Category: proprietary. OSI layer: 1. Systems: gateway, uplink. Kind: configuration rule.
Rule: If gateway.connector_port is p1, uplink.media must be copper; if gateway.connector_port is p2, uplink.media must be fiber_sr; if gateway.connector_port is p3, uplink.media must be fiber_lr; if gateway.connector_port is p4, uplink.media must be dac. Each port class of the Velquor Gate connector accepts exactly one medium.
If violated: the uplink link-state check fails with: "VQ-7316 'connector port rejected the attached medium'". The misconfiguration is counted as an OSI layer 1 fault.
```

```
VQ-R010 - Frames need a working link
Category: generic. OSI layer: 2. Systems: uplink, router. Kind: knock-on rule.
Rule: The uplink frame-exchange check fails whenever the uplink link-state check is failing, whatever broke it. Frame exchange on the uplink depends on the physical link.
Symptom: the uplink frame-exchange check fails with: "no frames are exchanged on the uplink: the port has no usable carrier". This symptom appears at OSI layer 2, but the root cause is the misconfiguration that broke the uplink link-state check, and the fault is counted at that misconfiguration's own layer.
```

```
VQ-R019 - IP needs working frame exchange
Category: generic. OSI layer: 3. Systems: uplink, router. Kind: knock-on rule.
Rule: The IP path check to the relay address fails whenever the uplink frame-exchange check is failing, whatever broke it. The IP path depends on frame exchange with the next hop.
Symptom: the IP path check to the relay address fails with: "the next hop does not answer address resolution, so no IP packet leaves the site". This symptom appears at OSI layer 3, but the root cause is the misconfiguration that broke the uplink frame-exchange check, and the fault is counted at that misconfiguration's own layer.
```

Reasoning:

1. VQ-R019: a failing IP path check to the relay address with this message is the knock-on symptom of this rule, so the uplink frame-exchange check must be failing.
2. VQ-R010: a failing uplink frame-exchange check with this message is the knock-on symptom of this rule, so the uplink link-state check must be failing.
3. VQ-R004: the listed settings violate this rule (gateway.connector_port = p1, uplink.media = fiber_sr; allowed for uplink.media here: copper), which breaks the uplink link-state check. It is a layer 1 rule, so the misconfiguration is at layer 1.

## CONFLICT-001 - CONFLICT, 1 step, generic

```
An enterprise (internal domain kelcrol.example, site network 198.51.100.192/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: router (site router and tunnel endpoint), firewall (perimeter firewall), dns (DNS resolver), proxy (web proxy and PAC), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), ntp (time synchronization), directory (directory and user groups), agent (endpoint agent), logs (log forwarding).
The following settings have been proposed. Settings that are not listed are still open and can be given any value.
- gateway.inspect_tier = veil
- router.peer_route = static_via_wan
- firewall.relay_prefix = 203.0.113.192/26
- firewall.egress_tcp_set = 80_443_7443
- tls.session_reuse = session_id
- tls.node_layout = active_active
- directory.user_key = short_login
- agent.enroll_mode = device_code
- agent.session_mode = single
- agent.trust_store = pinned_gateway
Exactly one pair of the listed settings can never work together, whatever values the open settings take.
Question: which pair of settings is in conflict?
A. tls.session_reuse and agent.trust_store
B. tls.session_reuse and agent.session_mode
C. router.peer_route and tls.session_reuse
D. tls.session_reuse and tls.node_layout
Answer with the letter of the correct option only.
```

Correct answer: **D** (tls.session_reuse and tls.node_layout)

Rules used:

```
VQ-R027 - Session resumption across several inspection nodes
Category: generic. OSI layer: 5. Systems: tls. Kind: configuration rule.
Rule: If tls.node_layout is active_active, tls.session_reuse must be off or tickets_shared; if tls.node_layout is per_site, tls.session_reuse must be off or tickets_shared; other values of tls.node_layout (single, active_standby) are not restricted by this rule. When several nodes answer the same clients, a session can be resumed on another node only if the nodes share the ticket keys.
If violated: the TLS inspection trust check fails with: "the first connection succeeds; resumed sessions fail intermittently with 'session not found' until a full handshake is retried". The misconfiguration is counted as an OSI layer 5 fault.
```

Reasoning:

1. VQ-R027: with tls.session_reuse = session_id, this rule does not allow tls.node_layout = active_active. So tls.session_reuse and tls.node_layout cannot both stay as listed.

## CONFLICT-017 - CONFLICT, 1 step, proprietary

```
An enterprise (internal domain garmexo.example, site network 192.0.2.64/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: router (site router and tunnel endpoint), firewall (perimeter firewall), dns (DNS resolver), proxy (web proxy and PAC), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), ntp (time synchronization), directory (directory and user groups), agent (endpoint agent), logs (log forwarding).
The following settings have been proposed. Settings that are not listed are still open and can be given any value.
- gateway.connector_port = p2
- gateway.relay_lane = cobalt
- firewall.egress_udp_set = 53_123
- dns.response_filter = rebind_protection
- proxy.proxy_mode = chained
- proxy.connect_ports = any
- tls.session_reuse = off
- idp.binding = device_code
Exactly one pair of the listed settings can never work together, whatever values the open settings take.
Question: which pair of settings is in conflict?
A. dns.response_filter and proxy.connect_ports
B. dns.response_filter and proxy.proxy_mode
C. gateway.relay_lane and dns.response_filter
D. firewall.egress_udp_set and dns.response_filter
Answer with the letter of the correct option only.
```

Correct answer: **C** (gateway.relay_lane and dns.response_filter)

Rules used:

```
VQ-R055 - Relay lane and resolver answer filtering
Category: proprietary. OSI layer: 7. Systems: gateway, dns. Kind: configuration rule.
Rule: If gateway.relay_lane is cobalt, dns.response_filter must be none or block_new_domains; if gateway.relay_lane is umber, dns.response_filter must be none, rebind_protection or private_answer_strip; other values of gateway.relay_lane (amber, slate) are not restricted by this rule. Lane cobalt relay names resolve to addresses that answer filters for private ranges remove; lane umber relay names are rotated daily and count as new domains.
If violated: the name resolution check fails with: "VQ-6649 'relay name filtered by resolver'". The misconfiguration is counted as an OSI layer 7 fault.
```

Reasoning:

1. VQ-R055: with gateway.relay_lane = cobalt, this rule does not allow dns.response_filter = rebind_protection. So gateway.relay_lane and dns.response_filter cannot both stay as listed.

## CONFLICT-041 - CONFLICT, 2 steps, generic

```
An enterprise (internal domain rosholt.example, site network 198.51.100.128/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), router (site router and tunnel endpoint), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), ntp (time synchronization), directory (directory and user groups), agent (endpoint agent).
The following settings have been proposed. Settings that are not listed are still open and can be given any value.
- gateway.relay_lane = slate
- uplink.vlan_mode = double_tagged
- router.encap = tls_wrap
- tls.min_version = tls1_3
- idp.name_id = principal_name
- idp.signing_alg = rsa_sha1
- idp.session_cookie = none
- ntp.source = local_clock
- ntp.auth = symmetric_key
- directory.sync_protocol = scim
- agent.identity_attr = email
Exactly one pair of the listed settings can never work together, whatever values the open settings take.
Question: which pair of settings is in conflict?
A. uplink.vlan_mode and agent.identity_attr
B. idp.signing_alg and idp.session_cookie
C. idp.name_id and agent.identity_attr
D. idp.name_id and idp.signing_alg
Answer with the letter of the correct option only.
```

Correct answer: **C** (idp.name_id and agent.identity_attr)

Rules used:

```
VQ-R049 - Subject attribute must be the directory's user key
Category: generic. OSI layer: 7. Systems: idp, directory. Kind: configuration rule.
Rule: directory.user_key must have the same value as idp.name_id. The attribute sent as the subject must be the attribute by which the synchronized directory identifies users.
If violated: the single sign-on check fails with: "sign-in succeeds at the identity provider, then the gateway reports 'user not found' for every user". The misconfiguration is counted as an OSI layer 7 fault.
```

```
VQ-R050 - Agent identity must be the directory's user key
Category: generic. OSI layer: 7. Systems: directory, agent. Kind: configuration rule.
Rule: agent.identity_attr must have the same value as directory.user_key. The user attribute reported by the agent must be the attribute by which the synchronized directory identifies users.
If violated: the group policy assignment check fails with: "agents enroll, but every device is listed under 'unknown user' and receives the default policy". The misconfiguration is counted as an OSI layer 7 fault.
```

Reasoning:

1. VQ-R049: with idp.name_id = principal_name, this rule leaves only directory.user_key = principal_name (not listed, so it has to be set that way).
2. VQ-R050: with directory.user_key = principal_name, this rule does not allow agent.identity_attr = email. So idp.name_id and agent.identity_attr cannot both stay as listed.

## CONFLICT-055 - CONFLICT, 2 steps, proprietary

```
An enterprise (internal domain holstey.example, site network 192.0.2.192/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), router (site router and tunnel endpoint), dns (DNS resolver), proxy (web proxy and PAC), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), directory (directory and user groups), agent (endpoint agent), logs (log forwarding).
The following settings have been proposed. Settings that are not listed are still open and can be given any value.
- proxy.upstream_auth = none
- proxy.connect_ports = 443_7443
- idp.name_id = principal_name
- idp.binding = artifact
- idp.session_cookie = none
- directory.group_scope = nested
- agent.enroll_mode = device_code
- agent.identity_attr = principal_name
Exactly one pair of the listed settings can never work together, whatever values the open settings take.
Question: which pair of settings is in conflict?
A. idp.session_cookie and agent.enroll_mode
B. idp.name_id and idp.binding
C. idp.name_id and idp.session_cookie
D. idp.binding and agent.enroll_mode
Answer with the letter of the correct option only.
```

Correct answer: **D** (idp.binding and agent.enroll_mode)

Rules used:

```
VQ-R048 - Response binding must exist in the sign-in protocol
Category: generic. OSI layer: 7. Systems: idp. Kind: configuration rule.
Rule: If idp.protocol is saml, idp.binding must be http_post, http_redirect or artifact; if idp.protocol is oidc, idp.binding must be http_redirect or device_code; other values of idp.protocol (ldap, cert) are not restricted by this rule. Each sign-in protocol defines its own ways of carrying the response back.
If violated: the single sign-on check fails with: "the sign-in response never reaches the gateway: 'no handler for this response binding'". The misconfiguration is counted as an OSI layer 7 fault.
```

```
VQ-R064 - Identity source and agent enrollment flow
Category: proprietary. OSI layer: 7. Systems: idp, agent. Kind: configuration rule.
Rule: If idp.protocol is saml, agent.enroll_mode must be sso; if idp.protocol is oidc, agent.enroll_mode must be device_code; if idp.protocol is ldap, agent.enroll_mode must be token; if idp.protocol is cert, agent.enroll_mode must be cert. The Velquor Gate agent offers exactly one enrollment flow per identity provider protocol.
If violated: the endpoint agent enrollment check fails with: "VQ-5571 'enrollment flow not offered for this identity source'". The misconfiguration is counted as an OSI layer 7 fault.
```

Reasoning:

1. VQ-R048: with idp.binding = artifact, this rule leaves only idp.protocol = saml, ldap or cert (not listed, so it has to be set that way).
2. VQ-R064: with idp.protocol = saml, ldap or cert, this rule does not allow agent.enroll_mode = device_code. So idp.binding and agent.enroll_mode cannot both stay as listed.

## CONFLICT-081 - CONFLICT, 3 steps, generic

```
An enterprise (internal domain wildanu.example, site network 192.0.2.0/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), router (site router and tunnel endpoint), dns (DNS resolver), proxy (web proxy and PAC), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), directory (directory and user groups), agent (endpoint agent), logs (log forwarding).
The following settings have been proposed. Settings that are not listed are still open and can be given any value.
- gateway.tunnel_proto = gre
- gateway.log_stream = s_tree
- uplink.port_guard = off
- router.wan_speed = 1g
- dns.dnssec_validation = strict_local_anchor
- proxy.user_header_attr = email
- idp.name_id = short_login
- idp.assertion_ttl = 3600s
- logs.transport = https_443
- logs.compression = gzip
Exactly one pair of the listed settings can never work together, whatever values the open settings take.
Question: which pair of settings is in conflict?
A. proxy.user_header_attr and logs.transport
B. idp.assertion_ttl and logs.transport
C. idp.name_id and idp.assertion_ttl
D. proxy.user_header_attr and idp.name_id
Answer with the letter of the correct option only.
```

Correct answer: **D** (proxy.user_header_attr and idp.name_id)

Rules used:

```
VQ-R051 - Proxy must forward the identity the agents report
Category: generic. OSI layer: 7. Systems: proxy, agent. Kind: configuration rule.
Rule: proxy.user_header_attr must have the same value as agent.identity_attr. The proxy forwards the user identity in a header; it must be the same attribute the agents report, or one user appears as two.
If violated: the web access check through the gateway fails with: "requests that pass the proxy are attributed to a second, unknown identity and blocked by the default policy". The misconfiguration is counted as an OSI layer 7 fault.
```

```
VQ-R050 - Agent identity must be the directory's user key
Category: generic. OSI layer: 7. Systems: directory, agent. Kind: configuration rule.
Rule: agent.identity_attr must have the same value as directory.user_key. The user attribute reported by the agent must be the attribute by which the synchronized directory identifies users.
If violated: the group policy assignment check fails with: "agents enroll, but every device is listed under 'unknown user' and receives the default policy". The misconfiguration is counted as an OSI layer 7 fault.
```

```
VQ-R049 - Subject attribute must be the directory's user key
Category: generic. OSI layer: 7. Systems: idp, directory. Kind: configuration rule.
Rule: directory.user_key must have the same value as idp.name_id. The attribute sent as the subject must be the attribute by which the synchronized directory identifies users.
If violated: the single sign-on check fails with: "sign-in succeeds at the identity provider, then the gateway reports 'user not found' for every user". The misconfiguration is counted as an OSI layer 7 fault.
```

Reasoning:

1. VQ-R051: with proxy.user_header_attr = email, this rule leaves only agent.identity_attr = email (not listed, so it has to be set that way).
2. VQ-R050: with agent.identity_attr = email, this rule leaves only directory.user_key = email (not listed, so it has to be set that way).
3. VQ-R049: with directory.user_key = email, this rule does not allow idp.name_id = short_login. So proxy.user_header_attr and idp.name_id cannot both stay as listed.

## CONFLICT-093 - CONFLICT, 3 steps, proprietary

```
An enterprise (internal domain ulmdanu.example, site network 192.0.2.128/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), router (site router and tunnel endpoint), firewall (perimeter firewall), dns (DNS resolver), proxy (web proxy and PAC), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), directory (directory and user groups), agent (endpoint agent), logs (log forwarding).
The following settings have been proposed. Settings that are not listed are still open and can be given any value.
- gateway.relay_lane = umber
- uplink.port_speed = 10g
- uplink.frame_mtu = 9000
- uplink.port_guard = mac_limit_4
- firewall.egress_udp_set = 53_123_9143
- firewall.state_timeout = 120s
- dns.relay_zone_rule = stub
- dns.response_filter = private_answer_strip
- proxy.connect_ports = 443_8843
- logs.ack_mode = per_record_ack
Exactly one pair of the listed settings can never work together, whatever values the open settings take.
Question: which pair of settings is in conflict?
A. gateway.relay_lane and firewall.state_timeout
B. firewall.egress_udp_set and dns.response_filter
C. firewall.state_timeout and dns.response_filter
D. gateway.relay_lane and firewall.egress_udp_set
Answer with the letter of the correct option only.
```

Correct answer: **A** (gateway.relay_lane and firewall.state_timeout)

Rules used:

```
VQ-R029 - Relay lane and agent session mode
Category: proprietary. OSI layer: 5. Systems: gateway, agent. Kind: configuration rule.
Rule: If gateway.relay_lane is amber, agent.session_mode must be resumable; if gateway.relay_lane is cobalt, agent.session_mode must be mux; if gateway.relay_lane is slate, agent.session_mode must be sticky_node; if gateway.relay_lane is umber, agent.session_mode must be single. Each relay lane accepts exactly one kind of agent session.
If violated: the endpoint agent enrollment check fails with: "VQ-2289 'session ticket refused by relay'". The misconfiguration is counted as an OSI layer 5 fault.
```

```
VQ-R030 - Agent session mode and keepalive cadence
Category: proprietary. OSI layer: 5. Systems: agent. Kind: configuration rule.
Rule: If agent.session_mode is resumable, agent.keepalive must be 60s; if agent.session_mode is mux, agent.keepalive must be 20s; if agent.session_mode is sticky_node, agent.keepalive must be 300s; if agent.session_mode is single, agent.keepalive must be 900s. Each agent session mode has a fixed keepalive cadence in its session contract.
If violated: the endpoint agent enrollment check fails with: "VQ-7045 'keepalive cadence outside session contract'; the agent session is re-created every few minutes". The misconfiguration is counted as an OSI layer 5 fault.
```

```
VQ-R025 - Keepalive must be shorter than the firewall idle timeout
Category: generic. OSI layer: 4. Systems: firewall, agent. Kind: configuration rule.
Rule: If firewall.state_timeout is 30s, agent.keepalive must be 20s; if firewall.state_timeout is 120s, agent.keepalive must be 20s or 60s; if firewall.state_timeout is 600s, agent.keepalive must be 20s, 60s or 300s; other values of firewall.state_timeout (3600s) are not restricted by this rule. A stateful firewall forgets an idle connection after its timeout, so keepalives must come more often than that.
If violated: the endpoint agent enrollment check fails with: "the agent connects, then is cut off silently after an idle period; its next packet is answered with a reset". The misconfiguration is counted as an OSI layer 4 fault.
```

Reasoning:

1. VQ-R029: with gateway.relay_lane = umber, this rule leaves only agent.session_mode = single (not listed, so it has to be set that way).
2. VQ-R030: with agent.session_mode = single, this rule leaves only agent.keepalive = 900s (not listed, so it has to be set that way).
3. VQ-R025: with agent.keepalive = 900s, this rule does not allow firewall.state_timeout = 120s. So gateway.relay_lane and firewall.state_timeout cannot both stay as listed.

## MATCH-001 - MATCH, 1 step, generic

```
An enterprise (internal domain marmexo.example, site network 192.0.2.0/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), router (site router and tunnel endpoint), firewall (perimeter firewall), proxy (web proxy and PAC), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), ntp (time synchronization), directory (directory and user groups), agent (endpoint agent).
Settings on the Velquor Gate side:
- gateway.connector_port = p4
- gateway.tunnel_proto = udp_encap
- gateway.relay_lane = umber
- gateway.steering_mode = tunnel
- gateway.auth_method = oidc
- gateway.inspect_tier = frost
- gateway.log_stream = s_tree
- gateway.seat_ring = ring_b
Existing settings of the other systems:
- router.encap = udp_encap
- proxy.proxy_mode = explicit
- proxy.upstream_auth = negotiate
- tls.cipher_family = aead_chacha
- tls.session_reuse = off
- agent.session_mode = single
Settings that are not listed are still open and will be set to whatever is needed.
Question: for everything to connect without any fault, which value must firewall.tunnel_permit take?
A. ip_proto_50
B. tcp_443
C. udp_4500
D. ip_proto_47
Answer with the letter of the correct option only.
```

Correct answer: **C** (udp_4500)

Rules used:

```
VQ-R024 - Firewall must pass the tunnel's transport port
Category: generic. OSI layer: 4. Systems: router, firewall. Kind: configuration rule.
Rule: If router.encap is udp_encap, firewall.tunnel_permit must be udp_4500; if router.encap is tls_wrap, firewall.tunnel_permit must be tcp_443; other values of router.encap (ipsec_esp, gre) are not restricted by this rule. A tunnel encapsulated in UDP uses port 4500 and a tunnel wrapped in TLS uses TCP 443; the firewall must permit that port.
If violated: the site tunnel check fails with: "the tunnel never establishes: connection attempts to the peer's port time out at the firewall". The misconfiguration is counted as an OSI layer 4 fault.
```

Reasoning:

1. VQ-R024: with router.encap = udp_encap, this rule leaves only firewall.tunnel_permit = udp_4500.
2. Therefore firewall.tunnel_permit must be udp_4500; every other value breaks one of these rules.

## MATCH-019 - MATCH, 1 step, proprietary

```
An enterprise (internal domain wilwyth.example, site network 198.51.100.0/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), firewall (perimeter firewall), dns (DNS resolver), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), directory (directory and user groups), agent (endpoint agent), logs (log forwarding).
Settings on the Velquor Gate side:
- gateway.connector_port = p2
- gateway.tunnel_proto = gre
- gateway.relay_lane = slate
- gateway.steering_mode = tunnel
- gateway.auth_method = cert_auth
- gateway.inspect_tier = glass
- gateway.log_stream = s_tree
- gateway.seat_ring = ring_b
Existing settings of the other systems:
- uplink.port_speed = 1g
- dns.pac_host_record = none
- tls.inspection = off
- tls.cert_key_type = rsa2048
- idp.signing_alg = rsa_sha512
- agent.keepalive = 300s
- agent.identity_attr = principal_name
Settings that are not listed are still open and will be set to whatever is needed.
Question: for everything to connect without any fault, which value must agent.session_mode take?
A. single
B. resumable
C. mux
D. sticky_node
Answer with the letter of the correct option only.
```

Correct answer: **D** (sticky_node)

Rules used:

```
VQ-R030 - Agent session mode and keepalive cadence
Category: proprietary. OSI layer: 5. Systems: agent. Kind: configuration rule.
Rule: If agent.session_mode is resumable, agent.keepalive must be 60s; if agent.session_mode is mux, agent.keepalive must be 20s; if agent.session_mode is sticky_node, agent.keepalive must be 300s; if agent.session_mode is single, agent.keepalive must be 900s. Each agent session mode has a fixed keepalive cadence in its session contract.
If violated: the endpoint agent enrollment check fails with: "VQ-7045 'keepalive cadence outside session contract'; the agent session is re-created every few minutes". The misconfiguration is counted as an OSI layer 5 fault.
```

Reasoning:

1. VQ-R030: with agent.keepalive = 300s, this rule leaves only agent.session_mode = sticky_node.
2. Therefore agent.session_mode must be sticky_node; every other value breaks one of these rules.

## MATCH-041 - MATCH, 2 steps, generic

```
An enterprise (internal domain garwix.example, site network 192.0.2.192/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: uplink (uplink switch port), firewall (perimeter firewall), dns (DNS resolver), proxy (web proxy and PAC), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), directory (directory and user groups), agent (endpoint agent), logs (log forwarding).
Settings on the Velquor Gate side:
- gateway.connector_port = p1
- gateway.tunnel_proto = gre
- gateway.relay_lane = amber
- gateway.steering_mode = pac
- gateway.auth_method = saml
- gateway.inspect_tier = frost
- gateway.log_stream = s_tree
- gateway.seat_ring = ring_b
Existing settings of the other systems:
- uplink.duplex = auto
- firewall.tunnel_permit = udp_4500
- dns.relay_zone_rule = forward
- proxy.user_header_attr = principal_name
- idp.protocol = saml
Settings that are not listed are still open and will be set to whatever is needed.
Question: for everything to connect without any fault, which value must directory.user_key take?
A. short_login
B. employee_no
C. email
D. principal_name
Answer with the letter of the correct option only.
```

Correct answer: **D** (principal_name)

Rules used:

```
VQ-R051 - Proxy must forward the identity the agents report
Category: generic. OSI layer: 7. Systems: proxy, agent. Kind: configuration rule.
Rule: proxy.user_header_attr must have the same value as agent.identity_attr. The proxy forwards the user identity in a header; it must be the same attribute the agents report, or one user appears as two.
If violated: the web access check through the gateway fails with: "requests that pass the proxy are attributed to a second, unknown identity and blocked by the default policy". The misconfiguration is counted as an OSI layer 7 fault.
```

```
VQ-R050 - Agent identity must be the directory's user key
Category: generic. OSI layer: 7. Systems: directory, agent. Kind: configuration rule.
Rule: agent.identity_attr must have the same value as directory.user_key. The user attribute reported by the agent must be the attribute by which the synchronized directory identifies users.
If violated: the group policy assignment check fails with: "agents enroll, but every device is listed under 'unknown user' and receives the default policy". The misconfiguration is counted as an OSI layer 7 fault.
```

Reasoning:

1. VQ-R051: with proxy.user_header_attr = principal_name, this rule leaves only agent.identity_attr = principal_name (not listed, so it has to be set that way).
2. VQ-R050: with agent.identity_attr = principal_name, this rule leaves only directory.user_key = principal_name.
3. Therefore directory.user_key must be principal_name; every other value breaks one of these rules.

## MATCH-055 - MATCH, 2 steps, proprietary

```
An enterprise (internal domain yarmexo.example, site network 192.0.2.64/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: router (site router and tunnel endpoint), dns (DNS resolver), proxy (web proxy and PAC), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), agent (endpoint agent).
Settings on the Velquor Gate side:
- gateway.connector_port = p3
- gateway.tunnel_proto = udp_encap
- gateway.relay_lane = cobalt
- gateway.steering_mode = agent
- gateway.auth_method = cert_auth
- gateway.inspect_tier = shade
- gateway.log_stream = s_flat
- gateway.seat_ring = ring_c
Existing settings of the other systems:
- router.peer_route = none
- dns.resolver_mode = public_forward
- dns.response_filter = block_new_domains
- proxy.pac_rule = gateway_except_internal
- tls.cert_key_type = rsa4096
- idp.signing_alg = ecdsa_sha256
- idp.session_cookie = persistent_24h
- agent.trust_store = os_store
Settings that are not listed are still open and will be set to whatever is needed.
Question: for everything to connect without any fault, which value must agent.keepalive take?
A. 60s
B. 900s
C. 20s
D. 300s
Answer with the letter of the correct option only.
```

Correct answer: **C** (20s)

Rules used:

```
VQ-R029 - Relay lane and agent session mode
Category: proprietary. OSI layer: 5. Systems: gateway, agent. Kind: configuration rule.
Rule: If gateway.relay_lane is amber, agent.session_mode must be resumable; if gateway.relay_lane is cobalt, agent.session_mode must be mux; if gateway.relay_lane is slate, agent.session_mode must be sticky_node; if gateway.relay_lane is umber, agent.session_mode must be single. Each relay lane accepts exactly one kind of agent session.
If violated: the endpoint agent enrollment check fails with: "VQ-2289 'session ticket refused by relay'". The misconfiguration is counted as an OSI layer 5 fault.
```

```
VQ-R030 - Agent session mode and keepalive cadence
Category: proprietary. OSI layer: 5. Systems: agent. Kind: configuration rule.
Rule: If agent.session_mode is resumable, agent.keepalive must be 60s; if agent.session_mode is mux, agent.keepalive must be 20s; if agent.session_mode is sticky_node, agent.keepalive must be 300s; if agent.session_mode is single, agent.keepalive must be 900s. Each agent session mode has a fixed keepalive cadence in its session contract.
If violated: the endpoint agent enrollment check fails with: "VQ-7045 'keepalive cadence outside session contract'; the agent session is re-created every few minutes". The misconfiguration is counted as an OSI layer 5 fault.
```

Reasoning:

1. VQ-R029: with gateway.relay_lane = cobalt, this rule leaves only agent.session_mode = mux (not listed, so it has to be set that way).
2. VQ-R030: with agent.session_mode = mux, this rule leaves only agent.keepalive = 20s.
3. Therefore agent.keepalive must be 20s; every other value breaks one of these rules.

## MATCH-081 - MATCH, 3 steps, generic

```
An enterprise (internal domain ulmwix.example, site network 198.51.100.0/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: dns (DNS resolver), proxy (web proxy and PAC), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), directory (directory and user groups), agent (endpoint agent), logs (log forwarding).
Settings on the Velquor Gate side:
- gateway.connector_port = p1
- gateway.tunnel_proto = udp_encap
- gateway.relay_lane = cobalt
- gateway.steering_mode = pac
- gateway.auth_method = saml
- gateway.inspect_tier = glass
- gateway.log_stream = s_flat
- gateway.seat_ring = ring_c
Existing settings of the other systems:
- tls.cipher_family = aead_chacha
- tls.node_layout = active_active
- idp.name_id = short_login
- idp.signing_alg = ecdsa_sha256
- idp.binding = artifact
- agent.enroll_mode = sso
- agent.trust_store = pinned_gateway
- logs.transport = syslog_udp_514
Settings that are not listed are still open and will be set to whatever is needed.
Question: for everything to connect without any fault, which value must proxy.user_header_attr take?
A. email
B. short_login
C. principal_name
D. employee_no
Answer with the letter of the correct option only.
```

Correct answer: **B** (short_login)

Rules used:

```
VQ-R049 - Subject attribute must be the directory's user key
Category: generic. OSI layer: 7. Systems: idp, directory. Kind: configuration rule.
Rule: directory.user_key must have the same value as idp.name_id. The attribute sent as the subject must be the attribute by which the synchronized directory identifies users.
If violated: the single sign-on check fails with: "sign-in succeeds at the identity provider, then the gateway reports 'user not found' for every user". The misconfiguration is counted as an OSI layer 7 fault.
```

```
VQ-R050 - Agent identity must be the directory's user key
Category: generic. OSI layer: 7. Systems: directory, agent. Kind: configuration rule.
Rule: agent.identity_attr must have the same value as directory.user_key. The user attribute reported by the agent must be the attribute by which the synchronized directory identifies users.
If violated: the group policy assignment check fails with: "agents enroll, but every device is listed under 'unknown user' and receives the default policy". The misconfiguration is counted as an OSI layer 7 fault.
```

```
VQ-R051 - Proxy must forward the identity the agents report
Category: generic. OSI layer: 7. Systems: proxy, agent. Kind: configuration rule.
Rule: proxy.user_header_attr must have the same value as agent.identity_attr. The proxy forwards the user identity in a header; it must be the same attribute the agents report, or one user appears as two.
If violated: the web access check through the gateway fails with: "requests that pass the proxy are attributed to a second, unknown identity and blocked by the default policy". The misconfiguration is counted as an OSI layer 7 fault.
```

Reasoning:

1. VQ-R049: with idp.name_id = short_login, this rule leaves only directory.user_key = short_login (not listed, so it has to be set that way).
2. VQ-R050: with directory.user_key = short_login, this rule leaves only agent.identity_attr = short_login (not listed, so it has to be set that way).
3. VQ-R051: with agent.identity_attr = short_login, this rule leaves only proxy.user_header_attr = short_login.
4. Therefore proxy.user_header_attr must be short_login; every other value breaks one of these rules.

## MATCH-091 - MATCH, 3 steps, proprietary

```
An enterprise (internal domain garholt.example, site network 198.51.100.0/26) is deploying the Velquor Gate secure gateway. Systems connected to the gateway in this environment: router (site router and tunnel endpoint), dns (DNS resolver), tls (TLS inspection and certificates), idp (identity provider (single sign-on)), ntp (time synchronization), directory (directory and user groups), agent (endpoint agent), logs (log forwarding).
Settings on the Velquor Gate side:
- gateway.connector_port = p1
- gateway.tunnel_proto = gre
- gateway.relay_lane = umber
- gateway.steering_mode = tunnel
- gateway.auth_method = cert_auth
- gateway.inspect_tier = veil
- gateway.log_stream = s_flat
- gateway.seat_ring = ring_c
Existing settings of the other systems:
- tls.min_version = tls1_3
- idp.signing_alg = rsa_sha512
- idp.session_cookie = session_only
- ntp.max_skew = 1s
- directory.user_key = short_login
Settings that are not listed are still open and will be set to whatever is needed.
Question: for everything to connect without any fault, which value must logs.ack_mode take?
A. batch_ack
B. per_record_ack
C. window_ack
D. none_ack
Answer with the letter of the correct option only.
```

Correct answer: **B** (per_record_ack)

Rules used:

```
VQ-R039 - Log stream type and collector record format
Category: proprietary. OSI layer: 6. Systems: gateway, logs. Kind: configuration rule.
Rule: If gateway.log_stream is s_flat, logs.format must be flat_kv; if gateway.log_stream is s_tree, logs.format must be tree_json; if gateway.log_stream is s_pack, logs.format must be packed_bin; if gateway.log_stream is s_line, logs.format must be line_json. Each Velquor Gate log stream type writes one record format, and the collector must parse that format.
If violated: the log delivery check fails with: "VQ-8671 'unknown record encoding'; the collector receives data, but its parser rejects every record". The misconfiguration is counted as an OSI layer 6 fault.
```

```
VQ-R040 - Record format and payload codec
Category: proprietary. OSI layer: 6. Systems: logs. Kind: configuration rule.
Rule: If logs.format is flat_kv, logs.compression must be none; if logs.format is tree_json, logs.compression must be gzip; if logs.format is line_json, logs.compression must be zstd; if logs.format is packed_bin, logs.compression must be vq_pack. The Velquor Gate collector plug-in expects one payload codec per record format.
If violated: the log delivery check fails with: "VQ-3306 'payload codec does not fit record format'". The misconfiguration is counted as an OSI layer 6 fault.
```

```
VQ-R031 - Log compression and acknowledgement mode
Category: proprietary. OSI layer: 5. Systems: logs. Kind: configuration rule.
Rule: If logs.compression is none, logs.ack_mode must be per_record_ack; if logs.compression is gzip, logs.ack_mode must be batch_ack; if logs.compression is zstd, logs.ack_mode must be window_ack; if logs.compression is vq_pack, logs.ack_mode must be none_ack. The Velquor Gate log stream marks its session progress differently for each payload codec.
If violated: the log delivery check fails with: "VQ-4418 'stream progress marker mismatch'; the log stream restarts every few minutes and repeats records". The misconfiguration is counted as an OSI layer 5 fault.
```

Reasoning:

1. VQ-R039: with gateway.log_stream = s_flat, this rule leaves only logs.format = flat_kv (not listed, so it has to be set that way).
2. VQ-R040: with logs.format = flat_kv, this rule leaves only logs.compression = none (not listed, so it has to be set that way).
3. VQ-R031: with logs.compression = none, this rule leaves only logs.ack_mode = per_record_ack.
4. Therefore logs.ack_mode must be per_record_ack; every other value breaks one of these rules.
