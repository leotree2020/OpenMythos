"""SANDBOX: not evidence.

exam_v1 - the rule base of the fictional world (world.py). Two kinds of rules:

  config      a constraint between settings. Form: when every `cond` atom holds and `src` has a value listed in
              `table`, `dst` must be one of table[src value]; otherwise the rule is VIOLATED: the check `service` fails
              with `error`. Values of `src` that are not in `table` are not constrained by the rule.
  dependency  a knock-on failure. Form: when every `cond` atom holds and the check `needs` is failing (for any reason),
              the check `service` fails with `error`. A dependency rule is never a root cause.

Every rule has: a unique id, the OSI layer it is counted at, a category ("generic" = a principle that holds in real
networks in general; "proprietary" = a convention of the fictional product, with invented names and values), the
systems it involves (1 to 3) and its observable symptom. A rule is active only in environments that contain all its
systems.

Layer convention of this rule base: 1 physical signalling and media; 2 frames, VLAN tags, hardware addresses; 3 IP
packets, routes, address translation, IP protocol numbers; 4 TCP/UDP ports, segments, connection state; 5 session
establishment, resumption, keepalive contracts and acknowledgements; 6 encryption, certificates, signatures, encodings
and record formats; 7 application protocols and their policies (DNS, HTTP proxying, sign-in, directory, time service).
"""
import world as W

G, P = "generic", "proprietary"
RULES = []


def _systems(settings):
    out = []
    for s in settings:
        if W.system_of(s) not in out:
            out.append(W.system_of(s))
    return sorted(out, key=W.SYSTEM_IDS.index)


def _add(rule):
    rule["id"] = "VQ-R%03d" % (len(RULES) + 1)
    RULES.append(rule)


def cfg(layer, cat, title, service, src, dst, table, error, why, cond=()):
    settings = [c[0] for c in cond] + [src, dst]
    _add({"kind": "config", "layer": layer, "category": cat, "title": title, "service": service,
          "cond": [[c[0], list(c[1])] for c in cond], "src": src, "dst": dst,
          "table": {k: list(v) for k, v in table.items()}, "error": error, "why": why,
          "systems": _systems(settings)})


def dep(layer, cat, title, service, needs, cond, error, why, systems=None):
    _add({"kind": "dependency", "layer": layer, "category": cat, "title": title, "service": service, "needs": needs,
          "cond": [[c[0], list(c[1])] for c in cond], "error": error, "why": why,
          "systems": systems or _systems([c[0] for c in cond])})


def same(values):
    return {v: [v] for v in values}


FOUR_ATTR = ["email", "principal_name", "short_login", "employee_no"]

# ---------------------------------------------------------------- layer 1
cfg(1, G, "Speed setting on both ends of the uplink", "link", "uplink.port_speed", "router.wan_speed",
    same(["100m", "1g", "10g", "auto"]),
    "link flaps or stays down; the two ends do not settle on a common speed",
    "Both ends of a link must be set the same way: the same fixed speed on both, or autonegotiation on both.")
cfg(1, G, "Duplex setting on both ends of the uplink", "link", "uplink.duplex", "router.wan_duplex",
    {"full": ["full"], "half": ["half", "auto"], "auto": ["auto", "half"]},
    "link is up, but late collisions and checksum errors keep climbing and throughput collapses under load",
    "An end that negotiates falls back to half duplex when the other end is fixed, so a fixed full-duplex end facing "
    "anything but a fixed full-duplex end is a duplex mismatch.")
cfg(1, G, "Same medium on both ends of the uplink", "link", "uplink.media", "router.wan_media",
    same(["copper", "fiber_sr", "fiber_lr", "dac"]),
    "link down; no signal is detected on the port",
    "The two ends of a link must use the same physical medium and optics.")
cfg(1, P, "Connector port class and uplink medium", "link", "gateway.connector_port", "uplink.media",
    {"p1": ["copper"], "p2": ["fiber_sr"], "p3": ["fiber_lr"], "p4": ["dac"]},
    "VQ-7316 'connector port rejected the attached medium'",
    "Each port class of the Velquor Gate connector accepts exactly one medium.")
cfg(1, P, "Connector port class and uplink speed", "link", "gateway.connector_port", "uplink.port_speed",
    {"p1": ["100m", "1g"], "p2": ["1g"], "p3": ["1g", "10g"], "p4": ["10g"]},
    "VQ-2950 'line rate not offered on this connector port'",
    "Each port class of the Velquor Gate connector offers only certain line rates and never negotiates.")

# ---------------------------------------------------------------- layer 2
cfg(2, G, "VLAN tagging between switch port and router", "l2", "uplink.vlan_mode", "router.wan_tagging",
    {"access": ["untagged"], "trunk_native": ["untagged"], "trunk_tagged": ["dot1q"],
     "double_tagged": ["dot1ad_double"]},
    "link is up, but address resolution for the next hop gets no reply; frames are discarded for carrying the wrong "
    "VLAN tag",
    "The router must tag its frames the way the switch port expects them.")
cfg(2, G, "Frame size for double-tagged frames", "l2", "router.wan_tagging", "uplink.frame_mtu",
    {"dot1ad_double": ["1600", "9000", "9216"]},
    "small frames pass; full-size frames are counted as oversized and dropped on the switch port",
    "Two VLAN tags add eight bytes to a full-size frame, so the switch port must accept more than 1500 bytes.")
cfg(2, P, "Relay lane and the switch port address limit", "l2", "gateway.relay_lane", "uplink.port_guard",
    {"slate": ["off", "mac_limit_2", "mac_limit_4"], "umber": ["off", "mac_limit_4"]},
    "VQ-5083 'bearer address refused'; the switch port has been shut down by its address limit",
    "The connector presents one hardware address per lane bearer: two on lane slate, four on lane umber, one "
    "otherwise.")
cfg(2, P, "GRE bridging and the edge port guard", "l2", "gateway.tunnel_proto", "uplink.edge_mode",
    {"gre": ["normal", "edge", "edge_bpdu_filter"]},
    "VQ-1648 'bridge hello rejected'; the edge port was disabled after it received a bridge protocol frame",
    "With tunnel_proto gre the connector bridges and emits bridge protocol frames, which an edge port with the guard "
    "treats as a violation.")
dep(2, G, "Frames need a working link", "l2", "link", [],
    "no frames are exchanged on the uplink: the port has no usable carrier",
    "Frame exchange on the uplink depends on the physical link.", systems=["uplink", "router"])

# ---------------------------------------------------------------- layer 3
cfg(3, G, "Same tunnel encapsulation on gateway and router", "tunnel", "gateway.tunnel_proto", "router.encap",
    same(["ipsec_esp", "gre", "udp_encap", "tls_wrap"]),
    "tunnel stays down: the peer answers with a different encapsulation and the proposal is rejected",
    "Both tunnel endpoints must use the same encapsulation.")
cfg(3, G, "Firewall must pass the tunnel's IP protocol", "tunnel", "router.encap", "firewall.tunnel_permit",
    {"ipsec_esp": ["ip_proto_50"], "gre": ["ip_proto_47"]},
    "the tunnel control exchange completes, but encapsulated packets never return; the firewall counts drops of an "
    "IP protocol that is neither TCP nor UDP",
    "ESP is IP protocol 50 and GRE is IP protocol 47; neither has ports, so the firewall must permit the protocol "
    "number itself.")
cfg(3, G, "Tunnel MTU must leave room for the encapsulation", "tunnel", "router.encap", "router.tunnel_mtu",
    {"gre": ["1380", "1400", "1476"], "ipsec_esp": ["1380", "1400"], "udp_encap": ["1380", "1400"],
     "tls_wrap": ["1380"]},
    "small packets cross the tunnel; packets near full size with the don't-fragment bit set are dropped and large "
    "transfers stall",
    "The tunnel MTU may not exceed 1500 bytes minus the encapsulation overhead (budget: gre 24, ipsec_esp and "
    "udp_encap 100, tls_wrap 120 bytes).")
cfg(3, G, "Port-translating NAT and portless tunnel protocols", "tunnel", "firewall.src_nat", "router.encap",
    {"hide_pool": ["udp_encap", "tls_wrap"], "port_preserve": ["udp_encap", "tls_wrap"]},
    "tunnel packets leave the site, but replies cannot be mapped back by the address translation; traffic flows one "
    "way only",
    "A translation that works on ports cannot track ESP or GRE, which have none; such tunnels need an encapsulation "
    "inside UDP or TCP.")
cfg(3, G, "Tunnel steering needs a route into the tunnel", "tunnel", "gateway.steering_mode", "router.route_mode",
    {"tunnel": ["default_via_tunnel", "policy_route", "split_prefix"]},
    "the tunnel is up but carries no user traffic; traces show the traffic leaving by the ordinary internet route",
    "When traffic is steered by tunnel, the router needs a route that sends it into the tunnel.")
cfg(3, G, "The route to the tunnel peer must not point into the tunnel", "tunnel", "router.route_mode",
    "router.peer_route", {"default_via_tunnel": ["static_via_wan", "dynamic_via_wan"]},
    "the tunnel comes up, then flaps every few seconds: the route to the tunnel peer points into the tunnel itself",
    "With the default route in the tunnel, the peer's outer address needs its own route via the WAN, or the tunnel "
    "is routed through itself.")
cfg(3, P, "Relay lane and the firewall relay prefix", "path", "gateway.relay_lane", "firewall.relay_prefix",
    {"amber": ["203.0.113.0/26"], "cobalt": ["203.0.113.64/26"], "slate": ["203.0.113.128/26"],
     "umber": ["203.0.113.192/26"]},
    "VQ-8402 'relay address unreachable'; probes to the relay address get no reply",
    "Each relay lane of the Velquor Gate lives in its own address block, and the firewall must permit that block.")
cfg(3, P, "Relay lane and the router's route mode", "path", "gateway.relay_lane", "router.route_mode",
    {"cobalt": ["policy_route"], "slate": ["split_prefix"], "umber": ["split_prefix", "policy_route"]},
    "VQ-3771 'lane prefix not routed'",
    "Lanes cobalt, slate and umber announce their relays in a way that only certain route modes can follow.")
dep(3, G, "IP needs working frame exchange", "path", "l2", [],
    "the next hop does not answer address resolution, so no IP packet leaves the site",
    "The IP path depends on frame exchange with the next hop.", systems=["uplink", "router"])
dep(3, G, "A routed tunnel needs the IP path", "tunnel", "path",
    [("router.route_mode", ["default_via_tunnel", "policy_route", "split_prefix"])],
    "tunnel down: the peer is declared dead after unanswered probes",
    "A tunnel that carries traffic depends on the IP path to its peer.")

# ---------------------------------------------------------------- layer 4
cfg(4, P, "Relay lane and outbound TCP ports", "relay", "gateway.relay_lane", "firewall.egress_tcp_set",
    {"amber": ["80_443_7443", "80_443_7443_8843"], "cobalt": ["80_443_8843", "80_443_7443_8843"]},
    "VQ-6127 'relay port closed'; connection attempts to the relay port time out",
    "Lane amber relays listen on TCP 7443 and lane cobalt relays on TCP 8843.")
cfg(4, P, "Lane umber and outbound UDP 9143", "relay", "gateway.relay_lane", "firewall.egress_udp_set",
    {"umber": ["53_9143", "53_123_9143"]},
    "VQ-9534 'datagram lane silent'; datagrams to the relay are sent and nothing comes back",
    "Lane umber relays are reached over UDP 9143.")
cfg(4, G, "Time requests to an outside source need UDP 123", "time", "ntp.transport", "firewall.egress_udp_set",
    {"udp_123": ["53_123", "53_123_9143"]},
    "time requests leave the site and no replies arrive; the clock offset keeps growing",
    "A time source outside the site that is queried over UDP 123 is reachable only if the firewall permits that "
    "port.", cond=[("ntp.source", ["gateway_time", "external_pool"])])
cfg(4, G, "Firewall must pass the tunnel's transport port", "tunnel", "router.encap", "firewall.tunnel_permit",
    {"udp_encap": ["udp_4500"], "tls_wrap": ["tcp_443"]},
    "the tunnel never establishes: connection attempts to the peer's port time out at the firewall",
    "A tunnel encapsulated in UDP uses port 4500 and a tunnel wrapped in TLS uses TCP 443; the firewall must permit "
    "that port.")
cfg(4, G, "Keepalive must be shorter than the firewall idle timeout", "agent", "firewall.state_timeout",
    "agent.keepalive", {"30s": ["20s"], "120s": ["20s", "60s"], "600s": ["20s", "60s", "300s"]},
    "the agent connects, then is cut off silently after an idle period; its next packet is answered with a reset",
    "A stateful firewall forgets an idle connection after its timeout, so keepalives must come more often than that.")
cfg(4, G, "Segment size clamp when path discovery is blocked", "tunnel", "router.tunnel_mtu", "firewall.mss_clamp",
    {"1380": ["1340"], "1400": ["1340", "1360"], "1476": ["1340", "1360", "1436"]},
    "connections through the tunnel open normally; large responses hang while small ones complete",
    "When the firewall blocks the ICMP unreachable messages that path MTU discovery relies on, TCP segments must be "
    "clamped to the tunnel MTU minus 40 bytes or less.",
    cond=[("firewall.icmp_policy", ["block_all", "allow_echo"])])

# ---------------------------------------------------------------- layer 5
cfg(5, G, "Session resumption across several inspection nodes", "tlsi", "tls.node_layout", "tls.session_reuse",
    {"active_active": ["off", "tickets_shared"], "per_site": ["off", "tickets_shared"]},
    "the first connection succeeds; resumed sessions fail intermittently with 'session not found' until a full "
    "handshake is retried",
    "When several nodes answer the same clients, a session can be resumed on another node only if the nodes share "
    "the ticket keys.")
cfg(5, G, "Sign-in by redirect needs a session at the identity provider", "sso", "agent.enroll_mode",
    "idp.session_cookie", {"sso": ["session_only", "persistent_8h", "persistent_24h"]},
    "sign-in returns to the login page after every step; the session state is lost between redirects",
    "A sign-in that spans several redirects must be held together by a session at the identity provider.")
cfg(5, P, "Relay lane and agent session mode", "agent", "gateway.relay_lane", "agent.session_mode",
    {"amber": ["resumable"], "cobalt": ["mux"], "slate": ["sticky_node"], "umber": ["single"]},
    "VQ-2289 'session ticket refused by relay'",
    "Each relay lane accepts exactly one kind of agent session.")
cfg(5, P, "Agent session mode and keepalive cadence", "agent", "agent.session_mode", "agent.keepalive",
    {"resumable": ["60s"], "mux": ["20s"], "sticky_node": ["300s"], "single": ["900s"]},
    "VQ-7045 'keepalive cadence outside session contract'; the agent session is re-created every few minutes",
    "Each agent session mode has a fixed keepalive cadence in its session contract.")
cfg(5, P, "Log compression and acknowledgement mode", "logs", "logs.compression", "logs.ack_mode",
    {"none": ["per_record_ack"], "gzip": ["batch_ack"], "zstd": ["window_ack"], "vq_pack": ["none_ack"]},
    "VQ-4418 'stream progress marker mismatch'; the log stream restarts every few minutes and repeats records",
    "The Velquor Gate log stream marks its session progress differently for each payload codec.")
dep(5, G, "With tunnel steering the relay session rides the tunnel", "relay", "tunnel",
    [("gateway.steering_mode", ["tunnel"])],
    "the relay session resets: its transport through the tunnel is gone",
    "When traffic is steered by tunnel, the relay session depends on the tunnel.")
dep(5, G, "Without tunnel steering the relay session needs the IP path", "relay", "path",
    [("gateway.steering_mode", ["pac", "agent", "dns_redirect"])],
    "the relay session cannot be opened: connection attempts to the relay address get no answer",
    "When traffic is not steered by tunnel, the relay session depends on the direct IP path to the relay.")
dep(5, P, "Lane slate sessions depend on the clock", "relay", "time", [("gateway.relay_lane", ["slate"])],
    "VQ-5860 'session ticket outside its time box'",
    "Lane slate issues session tickets that are valid only inside a short time box.")

# ---------------------------------------------------------------- layer 6
cfg(6, G, "Inspection needs its root certificate on the clients", "tlsi", "tls.inspection", "tls.root_ca_deploy",
    {"selective": ["device_store", "device_and_browser"], "full": ["device_store", "device_and_browser"]},
    "clients show 'certificate issuer unknown' on inspected sites",
    "Inspection re-signs server certificates, so clients must trust the inspection root certificate in the device "
    "store.")
cfg(6, G, "Full inspection and the agent's trusted issuers", "agent", "tls.inspection", "agent.trust_store",
    {"full": ["os_store"]},
    "the agent's handshake fails: the certificate chain it is shown does not lead to an issuer it trusts",
    "Under full inspection the agent is shown re-signed certificates, which it accepts only if it trusts the "
    "issuers of the device store.")
cfg(6, G, "TLS 1.3 has no legacy cipher suites", "tlsi", "tls.min_version", "tls.cipher_family",
    {"tls1_3": ["aead_gcm", "aead_chacha", "mixed"]},
    "handshake failure: no cipher suite in common",
    "TLS 1.3 defines only AEAD cipher suites, so offering legacy suites alone leaves nothing to agree on.")
cfg(6, P, "Inspection tier and issuing key type", "tlsi", "gateway.inspect_tier", "tls.cert_key_type",
    {"glass": ["rsa2048"], "frost": ["ecdsa_p256"], "shade": ["rsa4096"], "veil": ["ecdsa_p384"]},
    "VQ-1193 'issuing key class not accepted for this tier'",
    "Each Velquor Gate inspection tier accepts an issuing certificate of exactly one key type.")
cfg(6, P, "Log stream type and collector record format", "logs", "gateway.log_stream", "logs.format",
    {"s_flat": ["flat_kv"], "s_tree": ["tree_json"], "s_pack": ["packed_bin"], "s_line": ["line_json"]},
    "VQ-8671 'unknown record encoding'; the collector receives data, but its parser rejects every record",
    "Each Velquor Gate log stream type writes one record format, and the collector must parse that format.")
cfg(6, P, "Record format and payload codec", "logs", "logs.format", "logs.compression",
    {"flat_kv": ["none"], "tree_json": ["gzip"], "line_json": ["zstd"], "packed_bin": ["vq_pack"]},
    "VQ-3306 'payload codec does not fit record format'",
    "The Velquor Gate collector plug-in expects one payload codec per record format.")
cfg(6, P, "Acknowledgement mode and record time encoding", "logs", "logs.ack_mode", "logs.time_field",
    {"none_ack": ["none"], "per_record_ack": ["epoch"], "batch_ack": ["utc"], "window_ack": ["local"]},
    "VQ-2061 'progress marker time encoding not readable'",
    "The Velquor Gate log stream writes its progress markers with one time encoding per acknowledgement mode.")
cfg(6, G, "SCIM records are UTF-8", "dirsync", "directory.sync_protocol", "directory.charset", {"scim": ["utf8"]},
    "the directory synchronization finishes with rejected entries: names with non-ASCII characters fail with "
    "'invalid byte sequence'",
    "SCIM carries JSON, which is encoded in UTF-8.")
cfg(6, G, "Compressed batches do not fit single datagrams", "logs", "logs.transport", "logs.compression",
    {"syslog_udp_514": ["none"]},
    "the collector shows truncated, unreadable records: each datagram holds a fragment of a compressed block",
    "Datagram syslog carries one self-contained record per datagram; a compressed stream cannot be cut into "
    "datagrams and decoded.")
cfg(6, G, "SHA-1 signatures are not accepted", "sso", "gateway.auth_method", "idp.signing_alg",
    {"saml": ["rsa_sha256", "ecdsa_sha256", "rsa_sha512"], "oidc": ["rsa_sha256", "ecdsa_sha256", "rsa_sha512"]},
    "the sign-in response is rejected: its signature algorithm is not accepted",
    "Signed sign-in responses must use a current hash; signatures made with SHA-1 are refused.")
dep(6, G, "Certificate validity depends on the clock", "tlsi", "time",
    [("tls.inspection", ["selective", "full", "bypass_list"])],
    "certificates are rejected as 'not yet valid or expired' although their dates are correct",
    "Certificate validity is judged against the local clock, so inspection trust depends on time synchronization.")
dep(6, G, "An agent that uses the device store depends on inspection trust", "agent", "tlsi",
    [("agent.trust_store", ["os_store"])],
    "agent enrollment fails while the secure channel is set up: the device reports a trust failure",
    "An agent that takes its trusted issuers from the device store fails with it when inspection trust is broken.")

# ---------------------------------------------------------------- layer 7
cfg(7, G, "Gateway and identity provider must speak the same sign-in protocol", "sso", "gateway.auth_method",
    "idp.protocol", {"saml": ["saml"], "oidc": ["oidc"], "ldap_bind": ["ldap"], "cert_auth": ["cert"]},
    "the identity provider rejects the sign-in request: unsupported request type",
    "The gateway's authentication method and the protocol offered by the identity provider must be the same.")
cfg(7, G, "Response binding must exist in the sign-in protocol", "sso", "idp.protocol", "idp.binding",
    {"saml": ["http_post", "http_redirect", "artifact"], "oidc": ["http_redirect", "device_code"]},
    "the sign-in response never reaches the gateway: 'no handler for this response binding'",
    "Each sign-in protocol defines its own ways of carrying the response back.")
cfg(7, G, "Subject attribute must be the directory's user key", "sso", "idp.name_id", "directory.user_key",
    same(FOUR_ATTR),
    "sign-in succeeds at the identity provider, then the gateway reports 'user not found' for every user",
    "The attribute sent as the subject must be the attribute by which the synchronized directory identifies users.")
cfg(7, G, "Agent identity must be the directory's user key", "policy", "directory.user_key", "agent.identity_attr",
    same(FOUR_ATTR),
    "agents enroll, but every device is listed under 'unknown user' and receives the default policy",
    "The user attribute reported by the agent must be the attribute by which the synchronized directory identifies "
    "users.")
cfg(7, G, "Proxy must forward the identity the agents report", "web", "agent.identity_attr",
    "proxy.user_header_attr", same(FOUR_ATTR),
    "requests that pass the proxy are attributed to a second, unknown identity and blocked by the default policy",
    "The proxy forwards the user identity in a header; it must be the same attribute the agents report, or one "
    "user appears as two.")
cfg(7, G, "DNS redirection needs the resolver to forward to the gateway", "web", "gateway.steering_mode",
    "dns.resolver_mode", {"dns_redirect": ["forward_to_gateway"]},
    "names resolve to their ordinary addresses and traffic never reaches the gateway",
    "Steering by DNS redirection works only if the resolver forwards its queries to the gateway's resolvers.")
cfg(7, G, "An internal-only resolver needs a rule for the relay zone", "dns", "dns.resolver_mode",
    "dns.relay_zone_rule", {"internal_only": ["forward", "stub", "local_override"]},
    "the relay hostname returns 'no such name' from the internal resolver",
    "A resolver that answers internal names only cannot resolve an outside zone unless that zone is forwarded, "
    "stubbed or overridden locally.")
cfg(7, G, "Redirected answers fail strict signature validation", "dns", "dns.resolver_mode", "dns.dnssec_validation",
    {"forward_to_gateway": ["off", "permissive"]},
    "redirected answers are discarded with 'validation failure'",
    "Answers rewritten by a redirecting forwarder no longer match the zone's signatures, so strict validation drops "
    "them.")
cfg(7, P, "Relay lane and resolver answer filtering", "dns", "gateway.relay_lane", "dns.response_filter",
    {"cobalt": ["none", "block_new_domains"], "umber": ["none", "rebind_protection", "private_answer_strip"]},
    "VQ-6649 'relay name filtered by resolver'",
    "Lane cobalt relay names resolve to addresses that answer filters for private ranges remove; lane umber relay "
    "names are rotated daily and count as new domains.")
cfg(7, G, "PAC delivery needs its host record", "web", "proxy.pac_delivery", "dns.pac_host_record",
    {"wpad_dns": ["wpad_name"], "static_url": ["custom_name"]},
    "clients never request the PAC file because its host name does not resolve; browsers fall back to direct "
    "access",
    "A PAC file found by name needs the matching host record on the resolver.")
cfg(7, G, "PAC steering needs a way to deliver the PAC file", "web", "gateway.steering_mode", "proxy.pac_delivery",
    {"pac": ["wpad_dns", "wpad_dhcp", "static_url"]},
    "browsers have no proxy configuration and go direct",
    "Steering by PAC file works only if the PAC file is delivered to browsers.")
cfg(7, G, "PAC steering needs a PAC rule that points to the gateway", "web", "gateway.steering_mode",
    "proxy.pac_rule", {"pac": ["all_to_gateway", "gateway_except_internal"]},
    "the PAC file is fetched, yet web requests leave directly and bypass the gateway",
    "Steering by PAC file works only if the PAC file sends web traffic to the gateway.")
cfg(7, G, "A transparent proxy cannot challenge for credentials", "web", "proxy.proxy_mode", "proxy.upstream_auth",
    {"transparent": ["none", "header_token"]},
    "clients keep receiving a proxy authentication challenge that they cannot answer for intercepted connections",
    "A client that does not know it is using a proxy does not answer proxy authentication challenges.")
cfg(7, P, "Relay lane and the proxy's CONNECT ports", "relay", "gateway.relay_lane", "proxy.connect_ports",
    {"amber": ["443_7443", "any"], "cobalt": ["443_8843", "any"]},
    "VQ-2714 'proxy refused relay port'; the proxy answers the CONNECT request with a refusal",
    "Through an explicit or chained proxy, lane amber needs CONNECT to port 7443 and lane cobalt to port 8843.",
    cond=[("proxy.proxy_mode", ["explicit", "chained"])])
cfg(7, P, "Seat ring and group shape", "dirsync", "gateway.seat_ring", "directory.group_scope",
    {"ring_a": ["flat"], "ring_b": ["nested"], "ring_c": ["dynamic"], "ring_d": ["ou_based"]},
    "VQ-9958 'group shape not accepted for this ring'",
    "Each Velquor Gate seat ring accepts groups of exactly one shape.")
cfg(7, P, "Seat ring and subject attribute", "sso", "gateway.seat_ring", "idp.name_id",
    {"ring_a": ["email"], "ring_b": ["principal_name"], "ring_c": ["short_login"], "ring_d": ["employee_no"]},
    "VQ-3482 'subject attribute does not fit seat ring'",
    "Each Velquor Gate seat ring identifies seats by exactly one user attribute.")
cfg(7, P, "Inspection tier and inspection scope", "tlsi", "gateway.inspect_tier", "tls.inspection",
    {"glass": ["off"], "frost": ["selective"], "shade": ["full"], "veil": ["bypass_list"]},
    "VQ-8025 'inspection scope differs from licensed tier'",
    "Each Velquor Gate inspection tier licenses exactly one inspection scope.")
cfg(7, P, "Identity source and agent enrollment flow", "agent", "idp.protocol", "agent.enroll_mode",
    {"saml": ["sso"], "oidc": ["device_code"], "ldap": ["token"], "cert": ["cert"]},
    "VQ-5571 'enrollment flow not offered for this identity source'",
    "The Velquor Gate agent offers exactly one enrollment flow per identity provider protocol.")
cfg(7, G, "Directory bind authentication needs a directory listener", "dirsync", "gateway.auth_method",
    "directory.sync_protocol", {"ldap_bind": ["ldap", "ldaps"]},
    "bind requests find no directory listener: 'directory service not offered'",
    "Authenticating users by directory bind requires the directory to be reachable over its directory protocol.")
cfg(7, G, "Short-lived assertions need a bounded clock offset", "sso", "idp.assertion_ttl", "ntp.max_skew",
    {"60s": ["1s", "30s"], "300s": ["1s", "30s", "300s"], "900s": ["1s", "30s", "300s"],
     "3600s": ["1s", "30s", "300s"]},
    "sign-in fails intermittently with 'assertion not yet valid or already expired'",
    "An assertion is valid for a limited period, so the tolerated clock offset must be bounded and, for a "
    "60-second assertion, well below a minute.")
cfg(7, G, "Time transport and reply authentication must fit", "time", "ntp.transport", "ntp.auth",
    {"tcp_4460_secured": ["secured_cookie"], "udp_123": ["none", "symmetric_key", "autokey"],
     "broadcast": ["none", "symmetric_key", "autokey"]},
    "time replies are discarded: 'authentication data missing or of the wrong kind'",
    "The secured time transport authenticates replies with its cookies and nothing else; the plain transports "
    "cannot carry such cookies.")
dep(7, G, "The relay is found by name", "relay", "dns", [("dns.relay_zone_rule", ["none", "forward", "stub"])],
    "the relay session cannot start: the lookup of the relay hostname fails",
    "Unless the relay names are static local records, the relay session depends on name resolution.")
dep(7, G, "Short-lived assertions depend on the clock", "sso", "time", [("idp.assertion_ttl", ["60s", "300s"])],
    "sign-in fails: 'assertion outside its validity period'",
    "With a short assertion validity, single sign-on depends on time synchronization.")
dep(7, G, "Redirect sign-in returns through the relay", "sso", "relay", [("gateway.auth_method", ["saml", "oidc"])],
    "after the identity provider's page the browser never returns to the gateway: the callback address is "
    "unreachable",
    "With a redirect-based sign-in the response comes back through the relay session.")
dep(7, G, "Web access rides the relay session", "web", "relay",
    [("gateway.steering_mode", ["tunnel", "pac", "dns_redirect"])],
    "web requests time out at the gateway address",
    "When traffic is steered by tunnel, PAC file or DNS redirection, web access depends on the relay session.")
dep(7, G, "With agent steering web access needs the agent", "web", "agent", [("gateway.steering_mode", ["agent"])],
    "web requests leave the device unprotected: the agent is not forwarding",
    "When traffic is steered by the agent, web access depends on an enrolled agent.")
dep(7, G, "Inspected web access needs inspection trust", "web", "tlsi", [("tls.inspection", ["selective", "full"])],
    "browsers report a secure connection failure on inspected sites",
    "When web traffic is inspected, web access depends on inspection trust.")
dep(7, G, "Group policy needs synchronized groups", "policy", "dirsync",
    [("directory.sync_protocol", ["ldap", "ldaps", "scim"])],
    "users receive the default policy: their group membership is unknown to the gateway",
    "With an automatic synchronization protocol, group policy depends on directory synchronization.")
dep(7, G, "Group policy needs signed-in users", "policy", "sso",
    [("gateway.auth_method", ["saml", "oidc", "ldap_bind"])],
    "users are treated as anonymous and receive the default policy",
    "When users are authenticated by sign-in, group policy depends on single sign-on.")
dep(7, G, "Agent enrollment reaches the gateway through the relay", "agent", "relay",
    [("agent.enroll_mode", ["token", "cert", "device_code"])],
    "agent enrollment cannot reach the gateway: 'registration endpoint not reachable'",
    "Enrollment by token, certificate or device code depends on the relay session.")
dep(7, G, "Agent enrollment by sign-in needs single sign-on", "agent", "sso", [("agent.enroll_mode", ["sso"])],
    "agent enrollment stops at the sign-in step",
    "Enrollment by sign-in depends on single sign-on.")
dep(7, P, "The stream transport rides the relay session", "logs", "relay", [("logs.transport", ["vq_stream_9143"])],
    "VQ-1407 'stream has no carrier session'",
    "The Velquor Gate stream transport has no connection of its own; it is carried by the relay session.")
dep(7, G, "The log sender finds the collector by name", "logs", "dns",
    [("logs.transport", ["syslog_tcp_6514", "https_443"])],
    "the log sender cannot find the collector: the host name lookup fails",
    "With the connection-oriented log transports the collector is addressed by name, so log delivery depends on "
    "name resolution.")
dep(7, P, "Seat ring ring_d takes its census from the agents", "dirsync", "agent", [("gateway.seat_ring", ["ring_d"])],
    "VQ-7790 'no agent census for ring'",
    "Seat ring ring_d builds its user list from enrolled agents, so directory synchronization depends on agent "
    "enrollment.")
dep(7, P, "Tier veil withholds policy until inspection trust is confirmed", "policy", "tlsi",
    [("gateway.inspect_tier", ["veil"])],
    "VQ-4236 'tier policy withheld until inspection trust is confirmed'",
    "On inspection tier veil the gateway assigns group policy only after inspection trust has been confirmed.")
dep(7, G, "Forwarding resolvers need the IP path", "dns", "path",
    [("dns.resolver_mode", ["forward_to_gateway", "public_forward"])],
    "queries to the upstream forwarders time out",
    "A resolver that forwards to resolvers outside the site depends on the IP path.")
dep(7, G, "An outside time source is found by name", "time", "dns", [("ntp.source", ["gateway_time", "external_pool"])],
    "the time source cannot be contacted: its host name does not resolve",
    "A time source outside the site is addressed by name, so time synchronization depends on name resolution.")
dep(7, P, "Stream type s_pack stamps records with synchronized time", "logs", "time", [("gateway.log_stream", ["s_pack"])],
    "VQ-6903 'record stamps rejected by stream'",
    "Log stream type s_pack rejects records whose time stamps do not come from a synchronized clock.")

BY_ID = {r["id"]: r for r in RULES}


def settings_of(rule):
    """The settings a rule reads, in order: cond atoms, then src and dst (config rules)."""
    out = [c[0] for c in rule["cond"]]
    if rule["kind"] == "config":
        out += [rule["src"], rule["dst"]]
    return out


def validate():
    """Structural checks of the rule base against the world."""
    assert len({r["id"] for r in RULES}) == len(RULES)
    errors = set()
    for r in RULES:
        assert r["layer"] in range(1, 8) and r["category"] in (G, P), r["id"]
        assert 1 <= len(r["systems"]) <= 3, r["id"]
        assert r["service"] in W.SERVICE_IDS, r["id"]
        assert r["error"] not in errors, r["id"]
        errors.add(r["error"])
        for s, vals in r["cond"]:
            assert vals and all(v in W.DOMAIN[s] for v in vals) and len(vals) < len(W.DOMAIN[s]), r["id"]
        if r["kind"] == "config":
            assert r["src"] != r["dst"] and len(set(settings_of(r))) == len(settings_of(r)), r["id"]
            assert r["table"], r["id"]
            bad = 0
            for k, allowed in r["table"].items():
                assert k in W.DOMAIN[r["src"]] and allowed, r["id"]
                assert all(v in W.DOMAIN[r["dst"]] for v in allowed), r["id"]
                bad += len(W.DOMAIN[r["dst"]]) - len(allowed)
            assert bad > 0, r["id"]
        else:
            assert r["needs"] in W.SERVICE_IDS and r["needs"] != r["service"], r["id"]
    return True
