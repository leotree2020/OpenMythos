SANDBOX：不是证据

# Velquor Gate integration rule manual (exam_v1; fictional)

Everything in this manual is invented for an exam. Velquor Gate is not a real product.

Layer convention of this rule base: 1 physical signalling and media; 2 frames, VLAN tags, hardware addresses; 3 IP packets, routes, address translation, IP protocol numbers; 4 TCP/UDP ports, segments, connection state; 5 session establishment, resumption, keepalive contracts and acknowledgements; 6 encryption, certificates, signatures, encodings and record formats; 7 application protocols and their policies (DNS, HTTP proxying, sign-in, directory, time service).

A configuration rule is violated when its condition holds and the stated requirement is not met; a knock-on rule describes a check that fails because another check is failing. A rule applies only in environments that contain all the systems it names.

## VQ-R001 - Speed setting on both ends of the uplink

Category: generic. OSI layer: 1. Systems: uplink, router. Kind: configuration rule.  
Rule: router.wan_speed must have the same value as uplink.port_speed. Both ends of a link must be set the same way: the same fixed speed on both, or autonegotiation on both.  
If violated: the uplink link-state check fails with: "link flaps or stays down; the two ends do not settle on a common speed". The misconfiguration is counted as an OSI layer 1 fault.

## VQ-R002 - Duplex setting on both ends of the uplink

Category: generic. OSI layer: 1. Systems: uplink, router. Kind: configuration rule.  
Rule: If uplink.duplex is full, router.wan_duplex must be full; if uplink.duplex is half, router.wan_duplex must be half or auto; if uplink.duplex is auto, router.wan_duplex must be auto or half. An end that negotiates falls back to half duplex when the other end is fixed, so a fixed full-duplex end facing anything but a fixed full-duplex end is a duplex mismatch.  
If violated: the uplink link-state check fails with: "link is up, but late collisions and checksum errors keep climbing and throughput collapses under load". The misconfiguration is counted as an OSI layer 1 fault.

## VQ-R003 - Same medium on both ends of the uplink

Category: generic. OSI layer: 1. Systems: uplink, router. Kind: configuration rule.  
Rule: router.wan_media must have the same value as uplink.media. The two ends of a link must use the same physical medium and optics.  
If violated: the uplink link-state check fails with: "link down; no signal is detected on the port". The misconfiguration is counted as an OSI layer 1 fault.

## VQ-R004 - Connector port class and uplink medium

Category: proprietary. OSI layer: 1. Systems: gateway, uplink. Kind: configuration rule.  
Rule: If gateway.connector_port is p1, uplink.media must be copper; if gateway.connector_port is p2, uplink.media must be fiber_sr; if gateway.connector_port is p3, uplink.media must be fiber_lr; if gateway.connector_port is p4, uplink.media must be dac. Each port class of the Velquor Gate connector accepts exactly one medium.  
If violated: the uplink link-state check fails with: "VQ-7316 'connector port rejected the attached medium'". The misconfiguration is counted as an OSI layer 1 fault.

## VQ-R005 - Connector port class and uplink speed

Category: proprietary. OSI layer: 1. Systems: gateway, uplink. Kind: configuration rule.  
Rule: If gateway.connector_port is p1, uplink.port_speed must be 100m or 1g; if gateway.connector_port is p2, uplink.port_speed must be 1g; if gateway.connector_port is p3, uplink.port_speed must be 1g or 10g; if gateway.connector_port is p4, uplink.port_speed must be 10g. Each port class of the Velquor Gate connector offers only certain line rates and never negotiates.  
If violated: the uplink link-state check fails with: "VQ-2950 'line rate not offered on this connector port'". The misconfiguration is counted as an OSI layer 1 fault.

## VQ-R006 - VLAN tagging between switch port and router

Category: generic. OSI layer: 2. Systems: uplink, router. Kind: configuration rule.  
Rule: If uplink.vlan_mode is access, router.wan_tagging must be untagged; if uplink.vlan_mode is trunk_native, router.wan_tagging must be untagged; if uplink.vlan_mode is trunk_tagged, router.wan_tagging must be dot1q; if uplink.vlan_mode is double_tagged, router.wan_tagging must be dot1ad_double. The router must tag its frames the way the switch port expects them.  
If violated: the uplink frame-exchange check fails with: "link is up, but address resolution for the next hop gets no reply; frames are discarded for carrying the wrong VLAN tag". The misconfiguration is counted as an OSI layer 2 fault.

## VQ-R007 - Frame size for double-tagged frames

Category: generic. OSI layer: 2. Systems: uplink, router. Kind: configuration rule.  
Rule: If router.wan_tagging is dot1ad_double, uplink.frame_mtu must be 1600, 9000 or 9216; other values of router.wan_tagging (untagged, dot1q, priority_only) are not restricted by this rule. Two VLAN tags add eight bytes to a full-size frame, so the switch port must accept more than 1500 bytes.  
If violated: the uplink frame-exchange check fails with: "small frames pass; full-size frames are counted as oversized and dropped on the switch port". The misconfiguration is counted as an OSI layer 2 fault.

## VQ-R008 - Relay lane and the switch port address limit

Category: proprietary. OSI layer: 2. Systems: gateway, uplink. Kind: configuration rule.  
Rule: If gateway.relay_lane is slate, uplink.port_guard must be off, mac_limit_2 or mac_limit_4; if gateway.relay_lane is umber, uplink.port_guard must be off or mac_limit_4; other values of gateway.relay_lane (amber, cobalt) are not restricted by this rule. The connector presents one hardware address per lane bearer: two on lane slate, four on lane umber, one otherwise.  
If violated: the uplink frame-exchange check fails with: "VQ-5083 'bearer address refused'; the switch port has been shut down by its address limit". The misconfiguration is counted as an OSI layer 2 fault.

## VQ-R009 - GRE bridging and the edge port guard

Category: proprietary. OSI layer: 2. Systems: gateway, uplink. Kind: configuration rule.  
Rule: If gateway.tunnel_proto is gre, uplink.edge_mode must be normal, edge or edge_bpdu_filter; other values of gateway.tunnel_proto (ipsec_esp, udp_encap, tls_wrap) are not restricted by this rule. With tunnel_proto gre the connector bridges and emits bridge protocol frames, which an edge port with the guard treats as a violation.  
If violated: the uplink frame-exchange check fails with: "VQ-1648 'bridge hello rejected'; the edge port was disabled after it received a bridge protocol frame". The misconfiguration is counted as an OSI layer 2 fault.

## VQ-R010 - Frames need a working link

Category: generic. OSI layer: 2. Systems: uplink, router. Kind: knock-on rule.  
Rule: The uplink frame-exchange check fails whenever the uplink link-state check is failing, whatever broke it. Frame exchange on the uplink depends on the physical link.  
Symptom: the uplink frame-exchange check fails with: "no frames are exchanged on the uplink: the port has no usable carrier". This symptom appears at OSI layer 2, but the root cause is the misconfiguration that broke the uplink link-state check, and the fault is counted at that misconfiguration's own layer.

## VQ-R011 - Same tunnel encapsulation on gateway and router

Category: generic. OSI layer: 3. Systems: gateway, router. Kind: configuration rule.  
Rule: router.encap must have the same value as gateway.tunnel_proto. Both tunnel endpoints must use the same encapsulation.  
If violated: the site tunnel check fails with: "tunnel stays down: the peer answers with a different encapsulation and the proposal is rejected". The misconfiguration is counted as an OSI layer 3 fault.

## VQ-R012 - Firewall must pass the tunnel's IP protocol

Category: generic. OSI layer: 3. Systems: router, firewall. Kind: configuration rule.  
Rule: If router.encap is ipsec_esp, firewall.tunnel_permit must be ip_proto_50; if router.encap is gre, firewall.tunnel_permit must be ip_proto_47; other values of router.encap (udp_encap, tls_wrap) are not restricted by this rule. ESP is IP protocol 50 and GRE is IP protocol 47; neither has ports, so the firewall must permit the protocol number itself.  
If violated: the site tunnel check fails with: "the tunnel control exchange completes, but encapsulated packets never return; the firewall counts drops of an IP protocol that is neither TCP nor UDP". The misconfiguration is counted as an OSI layer 3 fault.

## VQ-R013 - Tunnel MTU must leave room for the encapsulation

Category: generic. OSI layer: 3. Systems: router. Kind: configuration rule.  
Rule: If router.encap is gre, router.tunnel_mtu must be 1380, 1400 or 1476; if router.encap is ipsec_esp, router.tunnel_mtu must be 1380 or 1400; if router.encap is udp_encap, router.tunnel_mtu must be 1380 or 1400; if router.encap is tls_wrap, router.tunnel_mtu must be 1380. The tunnel MTU may not exceed 1500 bytes minus the encapsulation overhead (budget: gre 24, ipsec_esp and udp_encap 100, tls_wrap 120 bytes).  
If violated: the site tunnel check fails with: "small packets cross the tunnel; packets near full size with the don't-fragment bit set are dropped and large transfers stall". The misconfiguration is counted as an OSI layer 3 fault.

## VQ-R014 - Port-translating NAT and portless tunnel protocols

Category: generic. OSI layer: 3. Systems: router, firewall. Kind: configuration rule.  
Rule: If firewall.src_nat is hide_pool, router.encap must be udp_encap or tls_wrap; if firewall.src_nat is port_preserve, router.encap must be udp_encap or tls_wrap; other values of firewall.src_nat (none, static_1to1) are not restricted by this rule. A translation that works on ports cannot track ESP or GRE, which have none; such tunnels need an encapsulation inside UDP or TCP.  
If violated: the site tunnel check fails with: "tunnel packets leave the site, but replies cannot be mapped back by the address translation; traffic flows one way only". The misconfiguration is counted as an OSI layer 3 fault.

## VQ-R015 - Tunnel steering needs a route into the tunnel

Category: generic. OSI layer: 3. Systems: gateway, router. Kind: configuration rule.  
Rule: If gateway.steering_mode is tunnel, router.route_mode must be default_via_tunnel, policy_route or split_prefix; other values of gateway.steering_mode (pac, agent, dns_redirect) are not restricted by this rule. When traffic is steered by tunnel, the router needs a route that sends it into the tunnel.  
If violated: the site tunnel check fails with: "the tunnel is up but carries no user traffic; traces show the traffic leaving by the ordinary internet route". The misconfiguration is counted as an OSI layer 3 fault.

## VQ-R016 - The route to the tunnel peer must not point into the tunnel

Category: generic. OSI layer: 3. Systems: router. Kind: configuration rule.  
Rule: If router.route_mode is default_via_tunnel, router.peer_route must be static_via_wan or dynamic_via_wan; other values of router.route_mode (policy_route, split_prefix, none) are not restricted by this rule. With the default route in the tunnel, the peer's outer address needs its own route via the WAN, or the tunnel is routed through itself.  
If violated: the site tunnel check fails with: "the tunnel comes up, then flaps every few seconds: the route to the tunnel peer points into the tunnel itself". The misconfiguration is counted as an OSI layer 3 fault.

## VQ-R017 - Relay lane and the firewall relay prefix

Category: proprietary. OSI layer: 3. Systems: gateway, firewall. Kind: configuration rule.  
Rule: If gateway.relay_lane is amber, firewall.relay_prefix must be 203.0.113.0/26; if gateway.relay_lane is cobalt, firewall.relay_prefix must be 203.0.113.64/26; if gateway.relay_lane is slate, firewall.relay_prefix must be 203.0.113.128/26; if gateway.relay_lane is umber, firewall.relay_prefix must be 203.0.113.192/26. Each relay lane of the Velquor Gate lives in its own address block, and the firewall must permit that block.  
If violated: the IP path check to the relay address fails with: "VQ-8402 'relay address unreachable'; probes to the relay address get no reply". The misconfiguration is counted as an OSI layer 3 fault.

## VQ-R018 - Relay lane and the router's route mode

Category: proprietary. OSI layer: 3. Systems: gateway, router. Kind: configuration rule.  
Rule: If gateway.relay_lane is cobalt, router.route_mode must be policy_route; if gateway.relay_lane is slate, router.route_mode must be split_prefix; if gateway.relay_lane is umber, router.route_mode must be split_prefix or policy_route; other values of gateway.relay_lane (amber) are not restricted by this rule. Lanes cobalt, slate and umber announce their relays in a way that only certain route modes can follow.  
If violated: the IP path check to the relay address fails with: "VQ-3771 'lane prefix not routed'". The misconfiguration is counted as an OSI layer 3 fault.

## VQ-R019 - IP needs working frame exchange

Category: generic. OSI layer: 3. Systems: uplink, router. Kind: knock-on rule.  
Rule: The IP path check to the relay address fails whenever the uplink frame-exchange check is failing, whatever broke it. The IP path depends on frame exchange with the next hop.  
Symptom: the IP path check to the relay address fails with: "the next hop does not answer address resolution, so no IP packet leaves the site". This symptom appears at OSI layer 3, but the root cause is the misconfiguration that broke the uplink frame-exchange check, and the fault is counted at that misconfiguration's own layer.

## VQ-R020 - A routed tunnel needs the IP path

Category: generic. OSI layer: 3. Systems: router. Kind: knock-on rule.  
Rule: When router.route_mode is default_via_tunnel, policy_route or split_prefix, the site tunnel check fails whenever the IP path check to the relay address is failing, whatever broke it. A tunnel that carries traffic depends on the IP path to its peer.  
Symptom: the site tunnel check fails with: "tunnel down: the peer is declared dead after unanswered probes". This symptom appears at OSI layer 3, but the root cause is the misconfiguration that broke the IP path check to the relay address, and the fault is counted at that misconfiguration's own layer.

## VQ-R021 - Relay lane and outbound TCP ports

Category: proprietary. OSI layer: 4. Systems: gateway, firewall. Kind: configuration rule.  
Rule: If gateway.relay_lane is amber, firewall.egress_tcp_set must be 80_443_7443 or 80_443_7443_8843; if gateway.relay_lane is cobalt, firewall.egress_tcp_set must be 80_443_8843 or 80_443_7443_8843; other values of gateway.relay_lane (slate, umber) are not restricted by this rule. Lane amber relays listen on TCP 7443 and lane cobalt relays on TCP 8843.  
If violated: the relay session check fails with: "VQ-6127 'relay port closed'; connection attempts to the relay port time out". The misconfiguration is counted as an OSI layer 4 fault.

## VQ-R022 - Lane umber and outbound UDP 9143

Category: proprietary. OSI layer: 4. Systems: gateway, firewall. Kind: configuration rule.  
Rule: If gateway.relay_lane is umber, firewall.egress_udp_set must be 53_9143 or 53_123_9143; other values of gateway.relay_lane (amber, cobalt, slate) are not restricted by this rule. Lane umber relays are reached over UDP 9143.  
If violated: the relay session check fails with: "VQ-9534 'datagram lane silent'; datagrams to the relay are sent and nothing comes back". The misconfiguration is counted as an OSI layer 4 fault.

## VQ-R023 - Time requests to an outside source need UDP 123

Category: generic. OSI layer: 4. Systems: firewall, ntp. Kind: configuration rule.  
Rule: When ntp.source is gateway_time or external_pool: if ntp.transport is udp_123, firewall.egress_udp_set must be 53_123 or 53_123_9143; other values of ntp.transport (tcp_4460_secured, broadcast, http_date) are not restricted by this rule. A time source outside the site that is queried over UDP 123 is reachable only if the firewall permits that port.  
If violated: the clock synchronization check fails with: "time requests leave the site and no replies arrive; the clock offset keeps growing". The misconfiguration is counted as an OSI layer 4 fault.

## VQ-R024 - Firewall must pass the tunnel's transport port

Category: generic. OSI layer: 4. Systems: router, firewall. Kind: configuration rule.  
Rule: If router.encap is udp_encap, firewall.tunnel_permit must be udp_4500; if router.encap is tls_wrap, firewall.tunnel_permit must be tcp_443; other values of router.encap (ipsec_esp, gre) are not restricted by this rule. A tunnel encapsulated in UDP uses port 4500 and a tunnel wrapped in TLS uses TCP 443; the firewall must permit that port.  
If violated: the site tunnel check fails with: "the tunnel never establishes: connection attempts to the peer's port time out at the firewall". The misconfiguration is counted as an OSI layer 4 fault.

## VQ-R025 - Keepalive must be shorter than the firewall idle timeout

Category: generic. OSI layer: 4. Systems: firewall, agent. Kind: configuration rule.  
Rule: If firewall.state_timeout is 30s, agent.keepalive must be 20s; if firewall.state_timeout is 120s, agent.keepalive must be 20s or 60s; if firewall.state_timeout is 600s, agent.keepalive must be 20s, 60s or 300s; other values of firewall.state_timeout (3600s) are not restricted by this rule. A stateful firewall forgets an idle connection after its timeout, so keepalives must come more often than that.  
If violated: the endpoint agent enrollment check fails with: "the agent connects, then is cut off silently after an idle period; its next packet is answered with a reset". The misconfiguration is counted as an OSI layer 4 fault.

## VQ-R026 - Segment size clamp when path discovery is blocked

Category: generic. OSI layer: 4. Systems: router, firewall. Kind: configuration rule.  
Rule: When firewall.icmp_policy is block_all or allow_echo: if router.tunnel_mtu is 1380, firewall.mss_clamp must be 1340; if router.tunnel_mtu is 1400, firewall.mss_clamp must be 1340 or 1360; if router.tunnel_mtu is 1476, firewall.mss_clamp must be 1340, 1360 or 1436; other values of router.tunnel_mtu (1500) are not restricted by this rule. When the firewall blocks the ICMP unreachable messages that path MTU discovery relies on, TCP segments must be clamped to the tunnel MTU minus 40 bytes or less.  
If violated: the site tunnel check fails with: "connections through the tunnel open normally; large responses hang while small ones complete". The misconfiguration is counted as an OSI layer 4 fault.

## VQ-R027 - Session resumption across several inspection nodes

Category: generic. OSI layer: 5. Systems: tls. Kind: configuration rule.  
Rule: If tls.node_layout is active_active, tls.session_reuse must be off or tickets_shared; if tls.node_layout is per_site, tls.session_reuse must be off or tickets_shared; other values of tls.node_layout (single, active_standby) are not restricted by this rule. When several nodes answer the same clients, a session can be resumed on another node only if the nodes share the ticket keys.  
If violated: the TLS inspection trust check fails with: "the first connection succeeds; resumed sessions fail intermittently with 'session not found' until a full handshake is retried". The misconfiguration is counted as an OSI layer 5 fault.

## VQ-R028 - Sign-in by redirect needs a session at the identity provider

Category: generic. OSI layer: 5. Systems: idp, agent. Kind: configuration rule.  
Rule: If agent.enroll_mode is sso, idp.session_cookie must be session_only, persistent_8h or persistent_24h; other values of agent.enroll_mode (token, cert, device_code) are not restricted by this rule. A sign-in that spans several redirects must be held together by a session at the identity provider.  
If violated: the single sign-on check fails with: "sign-in returns to the login page after every step; the session state is lost between redirects". The misconfiguration is counted as an OSI layer 5 fault.

## VQ-R029 - Relay lane and agent session mode

Category: proprietary. OSI layer: 5. Systems: gateway, agent. Kind: configuration rule.  
Rule: If gateway.relay_lane is amber, agent.session_mode must be resumable; if gateway.relay_lane is cobalt, agent.session_mode must be mux; if gateway.relay_lane is slate, agent.session_mode must be sticky_node; if gateway.relay_lane is umber, agent.session_mode must be single. Each relay lane accepts exactly one kind of agent session.  
If violated: the endpoint agent enrollment check fails with: "VQ-2289 'session ticket refused by relay'". The misconfiguration is counted as an OSI layer 5 fault.

## VQ-R030 - Agent session mode and keepalive cadence

Category: proprietary. OSI layer: 5. Systems: agent. Kind: configuration rule.  
Rule: If agent.session_mode is resumable, agent.keepalive must be 60s; if agent.session_mode is mux, agent.keepalive must be 20s; if agent.session_mode is sticky_node, agent.keepalive must be 300s; if agent.session_mode is single, agent.keepalive must be 900s. Each agent session mode has a fixed keepalive cadence in its session contract.  
If violated: the endpoint agent enrollment check fails with: "VQ-7045 'keepalive cadence outside session contract'; the agent session is re-created every few minutes". The misconfiguration is counted as an OSI layer 5 fault.

## VQ-R031 - Log compression and acknowledgement mode

Category: proprietary. OSI layer: 5. Systems: logs. Kind: configuration rule.  
Rule: If logs.compression is none, logs.ack_mode must be per_record_ack; if logs.compression is gzip, logs.ack_mode must be batch_ack; if logs.compression is zstd, logs.ack_mode must be window_ack; if logs.compression is vq_pack, logs.ack_mode must be none_ack. The Velquor Gate log stream marks its session progress differently for each payload codec.  
If violated: the log delivery check fails with: "VQ-4418 'stream progress marker mismatch'; the log stream restarts every few minutes and repeats records". The misconfiguration is counted as an OSI layer 5 fault.

## VQ-R032 - With tunnel steering the relay session rides the tunnel

Category: generic. OSI layer: 5. Systems: gateway. Kind: knock-on rule.  
Rule: When gateway.steering_mode is tunnel, the relay session check fails whenever the site tunnel check is failing, whatever broke it. When traffic is steered by tunnel, the relay session depends on the tunnel.  
Symptom: the relay session check fails with: "the relay session resets: its transport through the tunnel is gone". This symptom appears at OSI layer 5, but the root cause is the misconfiguration that broke the site tunnel check, and the fault is counted at that misconfiguration's own layer.

## VQ-R033 - Without tunnel steering the relay session needs the IP path

Category: generic. OSI layer: 5. Systems: gateway. Kind: knock-on rule.  
Rule: When gateway.steering_mode is pac, agent or dns_redirect, the relay session check fails whenever the IP path check to the relay address is failing, whatever broke it. When traffic is not steered by tunnel, the relay session depends on the direct IP path to the relay.  
Symptom: the relay session check fails with: "the relay session cannot be opened: connection attempts to the relay address get no answer". This symptom appears at OSI layer 5, but the root cause is the misconfiguration that broke the IP path check to the relay address, and the fault is counted at that misconfiguration's own layer.

## VQ-R034 - Lane slate sessions depend on the clock

Category: proprietary. OSI layer: 5. Systems: gateway. Kind: knock-on rule.  
Rule: When gateway.relay_lane is slate, the relay session check fails whenever the clock synchronization check is failing, whatever broke it. Lane slate issues session tickets that are valid only inside a short time box.  
Symptom: the relay session check fails with: "VQ-5860 'session ticket outside its time box'". This symptom appears at OSI layer 5, but the root cause is the misconfiguration that broke the clock synchronization check, and the fault is counted at that misconfiguration's own layer.

## VQ-R035 - Inspection needs its root certificate on the clients

Category: generic. OSI layer: 6. Systems: tls. Kind: configuration rule.  
Rule: If tls.inspection is selective, tls.root_ca_deploy must be device_store or device_and_browser; if tls.inspection is full, tls.root_ca_deploy must be device_store or device_and_browser; other values of tls.inspection (off, bypass_list) are not restricted by this rule. Inspection re-signs server certificates, so clients must trust the inspection root certificate in the device store.  
If violated: the TLS inspection trust check fails with: "clients show 'certificate issuer unknown' on inspected sites". The misconfiguration is counted as an OSI layer 6 fault.

## VQ-R036 - Full inspection and the agent's trusted issuers

Category: generic. OSI layer: 6. Systems: tls, agent. Kind: configuration rule.  
Rule: If tls.inspection is full, agent.trust_store must be os_store; other values of tls.inspection (off, selective, bypass_list) are not restricted by this rule. Under full inspection the agent is shown re-signed certificates, which it accepts only if it trusts the issuers of the device store.  
If violated: the endpoint agent enrollment check fails with: "the agent's handshake fails: the certificate chain it is shown does not lead to an issuer it trusts". The misconfiguration is counted as an OSI layer 6 fault.

## VQ-R037 - TLS 1.3 has no legacy cipher suites

Category: generic. OSI layer: 6. Systems: tls. Kind: configuration rule.  
Rule: If tls.min_version is tls1_3, tls.cipher_family must be aead_gcm, aead_chacha or mixed; other values of tls.min_version (tls1_0, tls1_1, tls1_2) are not restricted by this rule. TLS 1.3 defines only AEAD cipher suites, so offering legacy suites alone leaves nothing to agree on.  
If violated: the TLS inspection trust check fails with: "handshake failure: no cipher suite in common". The misconfiguration is counted as an OSI layer 6 fault.

## VQ-R038 - Inspection tier and issuing key type

Category: proprietary. OSI layer: 6. Systems: gateway, tls. Kind: configuration rule.  
Rule: If gateway.inspect_tier is glass, tls.cert_key_type must be rsa2048; if gateway.inspect_tier is frost, tls.cert_key_type must be ecdsa_p256; if gateway.inspect_tier is shade, tls.cert_key_type must be rsa4096; if gateway.inspect_tier is veil, tls.cert_key_type must be ecdsa_p384. Each Velquor Gate inspection tier accepts an issuing certificate of exactly one key type.  
If violated: the TLS inspection trust check fails with: "VQ-1193 'issuing key class not accepted for this tier'". The misconfiguration is counted as an OSI layer 6 fault.

## VQ-R039 - Log stream type and collector record format

Category: proprietary. OSI layer: 6. Systems: gateway, logs. Kind: configuration rule.  
Rule: If gateway.log_stream is s_flat, logs.format must be flat_kv; if gateway.log_stream is s_tree, logs.format must be tree_json; if gateway.log_stream is s_pack, logs.format must be packed_bin; if gateway.log_stream is s_line, logs.format must be line_json. Each Velquor Gate log stream type writes one record format, and the collector must parse that format.  
If violated: the log delivery check fails with: "VQ-8671 'unknown record encoding'; the collector receives data, but its parser rejects every record". The misconfiguration is counted as an OSI layer 6 fault.

## VQ-R040 - Record format and payload codec

Category: proprietary. OSI layer: 6. Systems: logs. Kind: configuration rule.  
Rule: If logs.format is flat_kv, logs.compression must be none; if logs.format is tree_json, logs.compression must be gzip; if logs.format is line_json, logs.compression must be zstd; if logs.format is packed_bin, logs.compression must be vq_pack. The Velquor Gate collector plug-in expects one payload codec per record format.  
If violated: the log delivery check fails with: "VQ-3306 'payload codec does not fit record format'". The misconfiguration is counted as an OSI layer 6 fault.

## VQ-R041 - Acknowledgement mode and record time encoding

Category: proprietary. OSI layer: 6. Systems: logs. Kind: configuration rule.  
Rule: If logs.ack_mode is none_ack, logs.time_field must be none; if logs.ack_mode is per_record_ack, logs.time_field must be epoch; if logs.ack_mode is batch_ack, logs.time_field must be utc; if logs.ack_mode is window_ack, logs.time_field must be local. The Velquor Gate log stream writes its progress markers with one time encoding per acknowledgement mode.  
If violated: the log delivery check fails with: "VQ-2061 'progress marker time encoding not readable'". The misconfiguration is counted as an OSI layer 6 fault.

## VQ-R042 - SCIM records are UTF-8

Category: generic. OSI layer: 6. Systems: directory. Kind: configuration rule.  
Rule: If directory.sync_protocol is scim, directory.charset must be utf8; other values of directory.sync_protocol (ldap, ldaps, csv_drop) are not restricted by this rule. SCIM carries JSON, which is encoded in UTF-8.  
If violated: the directory synchronization check fails with: "the directory synchronization finishes with rejected entries: names with non-ASCII characters fail with 'invalid byte sequence'". The misconfiguration is counted as an OSI layer 6 fault.

## VQ-R043 - Compressed batches do not fit single datagrams

Category: generic. OSI layer: 6. Systems: logs. Kind: configuration rule.  
Rule: If logs.transport is syslog_udp_514, logs.compression must be none; other values of logs.transport (syslog_tcp_6514, https_443, vq_stream_9143) are not restricted by this rule. Datagram syslog carries one self-contained record per datagram; a compressed stream cannot be cut into datagrams and decoded.  
If violated: the log delivery check fails with: "the collector shows truncated, unreadable records: each datagram holds a fragment of a compressed block". The misconfiguration is counted as an OSI layer 6 fault.

## VQ-R044 - SHA-1 signatures are not accepted

Category: generic. OSI layer: 6. Systems: gateway, idp. Kind: configuration rule.  
Rule: If gateway.auth_method is saml, idp.signing_alg must be rsa_sha256, ecdsa_sha256 or rsa_sha512; if gateway.auth_method is oidc, idp.signing_alg must be rsa_sha256, ecdsa_sha256 or rsa_sha512; other values of gateway.auth_method (ldap_bind, cert_auth) are not restricted by this rule. Signed sign-in responses must use a current hash; signatures made with SHA-1 are refused.  
If violated: the single sign-on check fails with: "the sign-in response is rejected: its signature algorithm is not accepted". The misconfiguration is counted as an OSI layer 6 fault.

## VQ-R045 - Certificate validity depends on the clock

Category: generic. OSI layer: 6. Systems: tls. Kind: knock-on rule.  
Rule: When tls.inspection is selective, full or bypass_list, the TLS inspection trust check fails whenever the clock synchronization check is failing, whatever broke it. Certificate validity is judged against the local clock, so inspection trust depends on time synchronization.  
Symptom: the TLS inspection trust check fails with: "certificates are rejected as 'not yet valid or expired' although their dates are correct". This symptom appears at OSI layer 6, but the root cause is the misconfiguration that broke the clock synchronization check, and the fault is counted at that misconfiguration's own layer.

## VQ-R046 - An agent that uses the device store depends on inspection trust

Category: generic. OSI layer: 6. Systems: agent. Kind: knock-on rule.  
Rule: When agent.trust_store is os_store, the endpoint agent enrollment check fails whenever the TLS inspection trust check is failing, whatever broke it. An agent that takes its trusted issuers from the device store fails with it when inspection trust is broken.  
Symptom: the endpoint agent enrollment check fails with: "agent enrollment fails while the secure channel is set up: the device reports a trust failure". This symptom appears at OSI layer 6, but the root cause is the misconfiguration that broke the TLS inspection trust check, and the fault is counted at that misconfiguration's own layer.

## VQ-R047 - Gateway and identity provider must speak the same sign-in protocol

Category: generic. OSI layer: 7. Systems: gateway, idp. Kind: configuration rule.  
Rule: If gateway.auth_method is saml, idp.protocol must be saml; if gateway.auth_method is oidc, idp.protocol must be oidc; if gateway.auth_method is ldap_bind, idp.protocol must be ldap; if gateway.auth_method is cert_auth, idp.protocol must be cert. The gateway's authentication method and the protocol offered by the identity provider must be the same.  
If violated: the single sign-on check fails with: "the identity provider rejects the sign-in request: unsupported request type". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R048 - Response binding must exist in the sign-in protocol

Category: generic. OSI layer: 7. Systems: idp. Kind: configuration rule.  
Rule: If idp.protocol is saml, idp.binding must be http_post, http_redirect or artifact; if idp.protocol is oidc, idp.binding must be http_redirect or device_code; other values of idp.protocol (ldap, cert) are not restricted by this rule. Each sign-in protocol defines its own ways of carrying the response back.  
If violated: the single sign-on check fails with: "the sign-in response never reaches the gateway: 'no handler for this response binding'". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R049 - Subject attribute must be the directory's user key

Category: generic. OSI layer: 7. Systems: idp, directory. Kind: configuration rule.  
Rule: directory.user_key must have the same value as idp.name_id. The attribute sent as the subject must be the attribute by which the synchronized directory identifies users.  
If violated: the single sign-on check fails with: "sign-in succeeds at the identity provider, then the gateway reports 'user not found' for every user". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R050 - Agent identity must be the directory's user key

Category: generic. OSI layer: 7. Systems: directory, agent. Kind: configuration rule.  
Rule: agent.identity_attr must have the same value as directory.user_key. The user attribute reported by the agent must be the attribute by which the synchronized directory identifies users.  
If violated: the group policy assignment check fails with: "agents enroll, but every device is listed under 'unknown user' and receives the default policy". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R051 - Proxy must forward the identity the agents report

Category: generic. OSI layer: 7. Systems: proxy, agent. Kind: configuration rule.  
Rule: proxy.user_header_attr must have the same value as agent.identity_attr. The proxy forwards the user identity in a header; it must be the same attribute the agents report, or one user appears as two.  
If violated: the web access check through the gateway fails with: "requests that pass the proxy are attributed to a second, unknown identity and blocked by the default policy". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R052 - DNS redirection needs the resolver to forward to the gateway

Category: generic. OSI layer: 7. Systems: gateway, dns. Kind: configuration rule.  
Rule: If gateway.steering_mode is dns_redirect, dns.resolver_mode must be forward_to_gateway; other values of gateway.steering_mode (tunnel, pac, agent) are not restricted by this rule. Steering by DNS redirection works only if the resolver forwards its queries to the gateway's resolvers.  
If violated: the web access check through the gateway fails with: "names resolve to their ordinary addresses and traffic never reaches the gateway". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R053 - An internal-only resolver needs a rule for the relay zone

Category: generic. OSI layer: 7. Systems: dns. Kind: configuration rule.  
Rule: If dns.resolver_mode is internal_only, dns.relay_zone_rule must be forward, stub or local_override; other values of dns.resolver_mode (forward_to_gateway, conditional_forward, public_forward) are not restricted by this rule. A resolver that answers internal names only cannot resolve an outside zone unless that zone is forwarded, stubbed or overridden locally.  
If violated: the name resolution check fails with: "the relay hostname returns 'no such name' from the internal resolver". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R054 - Redirected answers fail strict signature validation

Category: generic. OSI layer: 7. Systems: dns. Kind: configuration rule.  
Rule: If dns.resolver_mode is forward_to_gateway, dns.dnssec_validation must be off or permissive; other values of dns.resolver_mode (internal_only, conditional_forward, public_forward) are not restricted by this rule. Answers rewritten by a redirecting forwarder no longer match the zone's signatures, so strict validation drops them.  
If violated: the name resolution check fails with: "redirected answers are discarded with 'validation failure'". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R055 - Relay lane and resolver answer filtering

Category: proprietary. OSI layer: 7. Systems: gateway, dns. Kind: configuration rule.  
Rule: If gateway.relay_lane is cobalt, dns.response_filter must be none or block_new_domains; if gateway.relay_lane is umber, dns.response_filter must be none, rebind_protection or private_answer_strip; other values of gateway.relay_lane (amber, slate) are not restricted by this rule. Lane cobalt relay names resolve to addresses that answer filters for private ranges remove; lane umber relay names are rotated daily and count as new domains.  
If violated: the name resolution check fails with: "VQ-6649 'relay name filtered by resolver'". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R056 - PAC delivery needs its host record

Category: generic. OSI layer: 7. Systems: dns, proxy. Kind: configuration rule.  
Rule: If proxy.pac_delivery is wpad_dns, dns.pac_host_record must be wpad_name; if proxy.pac_delivery is static_url, dns.pac_host_record must be custom_name; other values of proxy.pac_delivery (wpad_dhcp, none) are not restricted by this rule. A PAC file found by name needs the matching host record on the resolver.  
If violated: the web access check through the gateway fails with: "clients never request the PAC file because its host name does not resolve; browsers fall back to direct access". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R057 - PAC steering needs a way to deliver the PAC file

Category: generic. OSI layer: 7. Systems: gateway, proxy. Kind: configuration rule.  
Rule: If gateway.steering_mode is pac, proxy.pac_delivery must be wpad_dns, wpad_dhcp or static_url; other values of gateway.steering_mode (tunnel, agent, dns_redirect) are not restricted by this rule. Steering by PAC file works only if the PAC file is delivered to browsers.  
If violated: the web access check through the gateway fails with: "browsers have no proxy configuration and go direct". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R058 - PAC steering needs a PAC rule that points to the gateway

Category: generic. OSI layer: 7. Systems: gateway, proxy. Kind: configuration rule.  
Rule: If gateway.steering_mode is pac, proxy.pac_rule must be all_to_gateway or gateway_except_internal; other values of gateway.steering_mode (tunnel, agent, dns_redirect) are not restricted by this rule. Steering by PAC file works only if the PAC file sends web traffic to the gateway.  
If violated: the web access check through the gateway fails with: "the PAC file is fetched, yet web requests leave directly and bypass the gateway". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R059 - A transparent proxy cannot challenge for credentials

Category: generic. OSI layer: 7. Systems: proxy. Kind: configuration rule.  
Rule: If proxy.proxy_mode is transparent, proxy.upstream_auth must be none or header_token; other values of proxy.proxy_mode (explicit, chained, none) are not restricted by this rule. A client that does not know it is using a proxy does not answer proxy authentication challenges.  
If violated: the web access check through the gateway fails with: "clients keep receiving a proxy authentication challenge that they cannot answer for intercepted connections". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R060 - Relay lane and the proxy's CONNECT ports

Category: proprietary. OSI layer: 7. Systems: gateway, proxy. Kind: configuration rule.  
Rule: When proxy.proxy_mode is explicit or chained: if gateway.relay_lane is amber, proxy.connect_ports must be 443_7443 or any; if gateway.relay_lane is cobalt, proxy.connect_ports must be 443_8843 or any; other values of gateway.relay_lane (slate, umber) are not restricted by this rule. Through an explicit or chained proxy, lane amber needs CONNECT to port 7443 and lane cobalt to port 8843.  
If violated: the relay session check fails with: "VQ-2714 'proxy refused relay port'; the proxy answers the CONNECT request with a refusal". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R061 - Seat ring and group shape

Category: proprietary. OSI layer: 7. Systems: gateway, directory. Kind: configuration rule.  
Rule: If gateway.seat_ring is ring_a, directory.group_scope must be flat; if gateway.seat_ring is ring_b, directory.group_scope must be nested; if gateway.seat_ring is ring_c, directory.group_scope must be dynamic; if gateway.seat_ring is ring_d, directory.group_scope must be ou_based. Each Velquor Gate seat ring accepts groups of exactly one shape.  
If violated: the directory synchronization check fails with: "VQ-9958 'group shape not accepted for this ring'". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R062 - Seat ring and subject attribute

Category: proprietary. OSI layer: 7. Systems: gateway, idp. Kind: configuration rule.  
Rule: If gateway.seat_ring is ring_a, idp.name_id must be email; if gateway.seat_ring is ring_b, idp.name_id must be principal_name; if gateway.seat_ring is ring_c, idp.name_id must be short_login; if gateway.seat_ring is ring_d, idp.name_id must be employee_no. Each Velquor Gate seat ring identifies seats by exactly one user attribute.  
If violated: the single sign-on check fails with: "VQ-3482 'subject attribute does not fit seat ring'". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R063 - Inspection tier and inspection scope

Category: proprietary. OSI layer: 7. Systems: gateway, tls. Kind: configuration rule.  
Rule: If gateway.inspect_tier is glass, tls.inspection must be off; if gateway.inspect_tier is frost, tls.inspection must be selective; if gateway.inspect_tier is shade, tls.inspection must be full; if gateway.inspect_tier is veil, tls.inspection must be bypass_list. Each Velquor Gate inspection tier licenses exactly one inspection scope.  
If violated: the TLS inspection trust check fails with: "VQ-8025 'inspection scope differs from licensed tier'". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R064 - Identity source and agent enrollment flow

Category: proprietary. OSI layer: 7. Systems: idp, agent. Kind: configuration rule.  
Rule: If idp.protocol is saml, agent.enroll_mode must be sso; if idp.protocol is oidc, agent.enroll_mode must be device_code; if idp.protocol is ldap, agent.enroll_mode must be token; if idp.protocol is cert, agent.enroll_mode must be cert. The Velquor Gate agent offers exactly one enrollment flow per identity provider protocol.  
If violated: the endpoint agent enrollment check fails with: "VQ-5571 'enrollment flow not offered for this identity source'". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R065 - Directory bind authentication needs a directory listener

Category: generic. OSI layer: 7. Systems: gateway, directory. Kind: configuration rule.  
Rule: If gateway.auth_method is ldap_bind, directory.sync_protocol must be ldap or ldaps; other values of gateway.auth_method (saml, oidc, cert_auth) are not restricted by this rule. Authenticating users by directory bind requires the directory to be reachable over its directory protocol.  
If violated: the directory synchronization check fails with: "bind requests find no directory listener: 'directory service not offered'". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R066 - Short-lived assertions need a bounded clock offset

Category: generic. OSI layer: 7. Systems: idp, ntp. Kind: configuration rule.  
Rule: If idp.assertion_ttl is 60s, ntp.max_skew must be 1s or 30s; if idp.assertion_ttl is 300s, ntp.max_skew must be 1s, 30s or 300s; if idp.assertion_ttl is 900s, ntp.max_skew must be 1s, 30s or 300s; if idp.assertion_ttl is 3600s, ntp.max_skew must be 1s, 30s or 300s. An assertion is valid for a limited period, so the tolerated clock offset must be bounded and, for a 60-second assertion, well below a minute.  
If violated: the single sign-on check fails with: "sign-in fails intermittently with 'assertion not yet valid or already expired'". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R067 - Time transport and reply authentication must fit

Category: generic. OSI layer: 7. Systems: ntp. Kind: configuration rule.  
Rule: If ntp.transport is tcp_4460_secured, ntp.auth must be secured_cookie; if ntp.transport is udp_123, ntp.auth must be none, symmetric_key or autokey; if ntp.transport is broadcast, ntp.auth must be none, symmetric_key or autokey; other values of ntp.transport (http_date) are not restricted by this rule. The secured time transport authenticates replies with its cookies and nothing else; the plain transports cannot carry such cookies.  
If violated: the clock synchronization check fails with: "time replies are discarded: 'authentication data missing or of the wrong kind'". The misconfiguration is counted as an OSI layer 7 fault.

## VQ-R068 - The relay is found by name

Category: generic. OSI layer: 7. Systems: dns. Kind: knock-on rule.  
Rule: When dns.relay_zone_rule is none, forward or stub, the relay session check fails whenever the name resolution check is failing, whatever broke it. Unless the relay names are static local records, the relay session depends on name resolution.  
Symptom: the relay session check fails with: "the relay session cannot start: the lookup of the relay hostname fails". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the name resolution check, and the fault is counted at that misconfiguration's own layer.

## VQ-R069 - Short-lived assertions depend on the clock

Category: generic. OSI layer: 7. Systems: idp. Kind: knock-on rule.  
Rule: When idp.assertion_ttl is 60s or 300s, the single sign-on check fails whenever the clock synchronization check is failing, whatever broke it. With a short assertion validity, single sign-on depends on time synchronization.  
Symptom: the single sign-on check fails with: "sign-in fails: 'assertion outside its validity period'". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the clock synchronization check, and the fault is counted at that misconfiguration's own layer.

## VQ-R070 - Redirect sign-in returns through the relay

Category: generic. OSI layer: 7. Systems: gateway. Kind: knock-on rule.  
Rule: When gateway.auth_method is saml or oidc, the single sign-on check fails whenever the relay session check is failing, whatever broke it. With a redirect-based sign-in the response comes back through the relay session.  
Symptom: the single sign-on check fails with: "after the identity provider's page the browser never returns to the gateway: the callback address is unreachable". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the relay session check, and the fault is counted at that misconfiguration's own layer.

## VQ-R071 - Web access rides the relay session

Category: generic. OSI layer: 7. Systems: gateway. Kind: knock-on rule.  
Rule: When gateway.steering_mode is tunnel, pac or dns_redirect, the web access check through the gateway fails whenever the relay session check is failing, whatever broke it. When traffic is steered by tunnel, PAC file or DNS redirection, web access depends on the relay session.  
Symptom: the web access check through the gateway fails with: "web requests time out at the gateway address". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the relay session check, and the fault is counted at that misconfiguration's own layer.

## VQ-R072 - With agent steering web access needs the agent

Category: generic. OSI layer: 7. Systems: gateway. Kind: knock-on rule.  
Rule: When gateway.steering_mode is agent, the web access check through the gateway fails whenever the endpoint agent enrollment check is failing, whatever broke it. When traffic is steered by the agent, web access depends on an enrolled agent.  
Symptom: the web access check through the gateway fails with: "web requests leave the device unprotected: the agent is not forwarding". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the endpoint agent enrollment check, and the fault is counted at that misconfiguration's own layer.

## VQ-R073 - Inspected web access needs inspection trust

Category: generic. OSI layer: 7. Systems: tls. Kind: knock-on rule.  
Rule: When tls.inspection is selective or full, the web access check through the gateway fails whenever the TLS inspection trust check is failing, whatever broke it. When web traffic is inspected, web access depends on inspection trust.  
Symptom: the web access check through the gateway fails with: "browsers report a secure connection failure on inspected sites". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the TLS inspection trust check, and the fault is counted at that misconfiguration's own layer.

## VQ-R074 - Group policy needs synchronized groups

Category: generic. OSI layer: 7. Systems: directory. Kind: knock-on rule.  
Rule: When directory.sync_protocol is ldap, ldaps or scim, the group policy assignment check fails whenever the directory synchronization check is failing, whatever broke it. With an automatic synchronization protocol, group policy depends on directory synchronization.  
Symptom: the group policy assignment check fails with: "users receive the default policy: their group membership is unknown to the gateway". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the directory synchronization check, and the fault is counted at that misconfiguration's own layer.

## VQ-R075 - Group policy needs signed-in users

Category: generic. OSI layer: 7. Systems: gateway. Kind: knock-on rule.  
Rule: When gateway.auth_method is saml, oidc or ldap_bind, the group policy assignment check fails whenever the single sign-on check is failing, whatever broke it. When users are authenticated by sign-in, group policy depends on single sign-on.  
Symptom: the group policy assignment check fails with: "users are treated as anonymous and receive the default policy". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the single sign-on check, and the fault is counted at that misconfiguration's own layer.

## VQ-R076 - Agent enrollment reaches the gateway through the relay

Category: generic. OSI layer: 7. Systems: agent. Kind: knock-on rule.  
Rule: When agent.enroll_mode is token, cert or device_code, the endpoint agent enrollment check fails whenever the relay session check is failing, whatever broke it. Enrollment by token, certificate or device code depends on the relay session.  
Symptom: the endpoint agent enrollment check fails with: "agent enrollment cannot reach the gateway: 'registration endpoint not reachable'". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the relay session check, and the fault is counted at that misconfiguration's own layer.

## VQ-R077 - Agent enrollment by sign-in needs single sign-on

Category: generic. OSI layer: 7. Systems: agent. Kind: knock-on rule.  
Rule: When agent.enroll_mode is sso, the endpoint agent enrollment check fails whenever the single sign-on check is failing, whatever broke it. Enrollment by sign-in depends on single sign-on.  
Symptom: the endpoint agent enrollment check fails with: "agent enrollment stops at the sign-in step". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the single sign-on check, and the fault is counted at that misconfiguration's own layer.

## VQ-R078 - The stream transport rides the relay session

Category: proprietary. OSI layer: 7. Systems: logs. Kind: knock-on rule.  
Rule: When logs.transport is vq_stream_9143, the log delivery check fails whenever the relay session check is failing, whatever broke it. The Velquor Gate stream transport has no connection of its own; it is carried by the relay session.  
Symptom: the log delivery check fails with: "VQ-1407 'stream has no carrier session'". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the relay session check, and the fault is counted at that misconfiguration's own layer.

## VQ-R079 - The log sender finds the collector by name

Category: generic. OSI layer: 7. Systems: logs. Kind: knock-on rule.  
Rule: When logs.transport is syslog_tcp_6514 or https_443, the log delivery check fails whenever the name resolution check is failing, whatever broke it. With the connection-oriented log transports the collector is addressed by name, so log delivery depends on name resolution.  
Symptom: the log delivery check fails with: "the log sender cannot find the collector: the host name lookup fails". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the name resolution check, and the fault is counted at that misconfiguration's own layer.

## VQ-R080 - Seat ring ring_d takes its census from the agents

Category: proprietary. OSI layer: 7. Systems: gateway. Kind: knock-on rule.  
Rule: When gateway.seat_ring is ring_d, the directory synchronization check fails whenever the endpoint agent enrollment check is failing, whatever broke it. Seat ring ring_d builds its user list from enrolled agents, so directory synchronization depends on agent enrollment.  
Symptom: the directory synchronization check fails with: "VQ-7790 'no agent census for ring'". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the endpoint agent enrollment check, and the fault is counted at that misconfiguration's own layer.

## VQ-R081 - Tier veil withholds policy until inspection trust is confirmed

Category: proprietary. OSI layer: 7. Systems: gateway. Kind: knock-on rule.  
Rule: When gateway.inspect_tier is veil, the group policy assignment check fails whenever the TLS inspection trust check is failing, whatever broke it. On inspection tier veil the gateway assigns group policy only after inspection trust has been confirmed.  
Symptom: the group policy assignment check fails with: "VQ-4236 'tier policy withheld until inspection trust is confirmed'". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the TLS inspection trust check, and the fault is counted at that misconfiguration's own layer.

## VQ-R082 - Forwarding resolvers need the IP path

Category: generic. OSI layer: 7. Systems: dns. Kind: knock-on rule.  
Rule: When dns.resolver_mode is forward_to_gateway or public_forward, the name resolution check fails whenever the IP path check to the relay address is failing, whatever broke it. A resolver that forwards to resolvers outside the site depends on the IP path.  
Symptom: the name resolution check fails with: "queries to the upstream forwarders time out". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the IP path check to the relay address, and the fault is counted at that misconfiguration's own layer.

## VQ-R083 - An outside time source is found by name

Category: generic. OSI layer: 7. Systems: ntp. Kind: knock-on rule.  
Rule: When ntp.source is gateway_time or external_pool, the clock synchronization check fails whenever the name resolution check is failing, whatever broke it. A time source outside the site is addressed by name, so time synchronization depends on name resolution.  
Symptom: the clock synchronization check fails with: "the time source cannot be contacted: its host name does not resolve". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the name resolution check, and the fault is counted at that misconfiguration's own layer.

## VQ-R084 - Stream type s_pack stamps records with synchronized time

Category: proprietary. OSI layer: 7. Systems: gateway. Kind: knock-on rule.  
Rule: When gateway.log_stream is s_pack, the log delivery check fails whenever the clock synchronization check is failing, whatever broke it. Log stream type s_pack rejects records whose time stamps do not come from a synchronized clock.  
Symptom: the log delivery check fails with: "VQ-6903 'record stamps rejected by stream'". This symptom appears at OSI layer 7, but the root cause is the misconfiguration that broke the clock synchronization check, and the fault is counted at that misconfiguration's own layer.
