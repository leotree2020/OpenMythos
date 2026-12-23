"""SANDBOX: not evidence.

exam_v1 - the fictional world: the systems an enterprise connects to the fictional secure gateway "Velquor Gate", and
the discrete settings of each system. Everything here is invented; no real vendor, product, network or document is
described. Addresses are from the documentation ranges only.

SYSTEMS is the single source: [(system id, role, description, [(setting, [values], description)])].
A setting is addressed as "<system>.<setting>".
"""

PRODUCT = "Velquor Gate"
GATEWAY = "gateway"

SYSTEMS = [
    ("gateway", "secure gateway (the product being deployed)",
     "The Velquor Gate tenant and its on-site connector. These are the settings on the gateway side.", [
        ("connector_port", ["p1", "p2", "p3", "p4"],
         "Which physical port class of the on-site connector is cabled to the uplink switch."),
        ("tunnel_proto", ["ipsec_esp", "gre", "udp_encap", "tls_wrap"],
         "Encapsulation the gateway uses for the site tunnel."),
        ("relay_lane", ["amber", "cobalt", "slate", "umber"],
         "Relay lane of the tenant: a Velquor Gate term for the family of relay nodes and transports in use."),
        ("steering_mode", ["tunnel", "pac", "agent", "dns_redirect"],
         "How user traffic is steered to the gateway: site tunnel, PAC file, endpoint agent or DNS redirection."),
        ("auth_method", ["saml", "oidc", "ldap_bind", "cert_auth"],
         "How the gateway authenticates users."),
        ("inspect_tier", ["glass", "frost", "shade", "veil"],
         "Licensed TLS inspection tier (Velquor Gate term)."),
        ("log_stream", ["s_flat", "s_tree", "s_pack", "s_line"],
         "Type of log stream the gateway emits (Velquor Gate term)."),
        ("seat_ring", ["ring_a", "ring_b", "ring_c", "ring_d"],
         "Seat ring of the tenant: a Velquor Gate term for how user seats are identified and grouped."),
     ]),
    ("uplink", "uplink switch port",
     "The switch port that the on-site connector and the site router's WAN side are cabled to.", [
        ("port_speed", ["100m", "1g", "10g", "auto"], "Speed setting of the switch port."),
        ("duplex", ["half", "full", "auto"], "Duplex setting of the switch port."),
        ("media", ["copper", "fiber_sr", "fiber_lr", "dac"], "Physical medium plugged into the switch port."),
        ("vlan_mode", ["access", "trunk_tagged", "trunk_native", "double_tagged"],
         "How the port handles VLAN tags for the router's traffic."),
        ("frame_mtu", ["1500", "1600", "9000", "9216"], "Largest frame payload the port accepts, in bytes."),
        ("port_guard", ["off", "mac_limit_1", "mac_limit_2", "mac_limit_4"],
         "Limit on how many source hardware addresses the port accepts."),
        ("edge_mode", ["normal", "edge", "edge_bpdu_guard", "edge_bpdu_filter"],
         "Spanning-tree role of the port: ordinary port, edge port, edge port that shuts on a bridge protocol frame, "
         "or edge port that ignores such frames."),
     ]),
    ("router", "site router and tunnel endpoint",
     "The site router: its WAN interface towards the uplink switch, the tunnel to the gateway and the routes.", [
        ("wan_speed", ["100m", "1g", "10g", "auto"], "Speed setting of the WAN interface."),
        ("wan_duplex", ["half", "full", "auto"], "Duplex setting of the WAN interface."),
        ("wan_media", ["copper", "fiber_sr", "fiber_lr", "dac"], "Physical medium of the WAN interface."),
        ("wan_tagging", ["untagged", "dot1q", "dot1ad_double", "priority_only"],
         "VLAN tagging the WAN interface puts on its frames."),
        ("encap", ["ipsec_esp", "gre", "udp_encap", "tls_wrap"], "Encapsulation of the tunnel to the gateway."),
        ("tunnel_mtu", ["1380", "1400", "1476", "1500"], "IP MTU configured on the tunnel interface, in bytes."),
        ("route_mode", ["default_via_tunnel", "policy_route", "split_prefix", "none"],
         "Which traffic the router sends into the tunnel."),
        ("peer_route", ["static_via_wan", "dynamic_via_wan", "follows_default", "none"],
         "How the router reaches the outer address of the tunnel peer."),
     ]),
    ("firewall", "perimeter firewall",
     "The firewall between the site and the internet.", [
        ("tunnel_permit", ["ip_proto_50", "ip_proto_47", "udp_4500", "tcp_443"],
         "What the single outbound rule reserved for the site tunnel permits."),
        ("relay_prefix", ["203.0.113.0/26", "203.0.113.64/26", "203.0.113.128/26", "203.0.113.192/26"],
         "Destination prefix the firewall permits for gateway relay traffic."),
        ("egress_tcp_set", ["80_443", "80_443_7443", "80_443_8843", "80_443_7443_8843"],
         "Outbound TCP destination ports that are permitted."),
        ("egress_udp_set", ["53", "53_123", "53_9143", "53_123_9143"],
         "Outbound UDP destination ports that are permitted."),
        ("state_timeout", ["30s", "120s", "600s", "3600s"],
         "Idle time after which the firewall forgets a connection."),
        ("mss_clamp", ["1340", "1360", "1436", "1460"],
         "Value to which the firewall rewrites the TCP maximum segment size of new connections, in bytes."),
        ("icmp_policy", ["block_all", "allow_echo", "allow_unreachable", "allow_all"],
         "Which ICMP messages the firewall lets through."),
        ("src_nat", ["none", "hide_pool", "static_1to1", "port_preserve"],
         "Source address translation applied to outbound traffic; hide_pool and port_preserve translate ports."),
     ]),
    ("dns", "DNS resolver",
     "The internal DNS resolver used by clients and servers of the site.", [
        ("resolver_mode", ["internal_only", "forward_to_gateway", "conditional_forward", "public_forward"],
         "Where the resolver sends queries it cannot answer itself."),
        ("relay_zone_rule", ["none", "forward", "stub", "local_override"],
         "Special handling of the zone that holds the gateway relay names; local_override means static local records."),
        ("pac_host_record", ["none", "wpad_name", "custom_name", "wildcard"],
         "Which host record for PAC file delivery exists on the resolver."),
        ("dnssec_validation", ["off", "permissive", "strict", "strict_local_anchor"],
         "How the resolver treats answers that fail signature validation."),
        ("response_filter", ["none", "block_new_domains", "rebind_protection", "private_answer_strip"],
         "Filtering the resolver applies to answers."),
     ]),
    ("proxy", "web proxy and PAC",
     "The existing web proxy and the PAC file handed to browsers.", [
        ("proxy_mode", ["explicit", "transparent", "chained", "none"],
         "How the proxy receives traffic; chained means it forwards to the gateway as its parent."),
        ("pac_delivery", ["wpad_dns", "wpad_dhcp", "static_url", "none"],
         "How browsers find the PAC file."),
        ("pac_rule", ["all_direct", "all_to_gateway", "gateway_except_internal", "internal_only_proxy"],
         "What the PAC file tells browsers to do."),
        ("upstream_auth", ["none", "basic", "negotiate", "header_token"],
         "How the proxy authenticates users."),
        ("connect_ports", ["443_only", "443_7443", "443_8843", "any"],
         "Destination ports for which the proxy accepts CONNECT requests."),
        ("user_header_attr", ["email", "principal_name", "short_login", "employee_no"],
         "User attribute the proxy forwards in its identity header."),
     ]),
    ("tls", "TLS inspection and certificates",
     "TLS inspection of web traffic and the certificates it uses.", [
        ("inspection", ["off", "selective", "full", "bypass_list"],
         "Scope of TLS inspection; bypass_list means inspection is configured but every destination is exempt."),
        ("root_ca_deploy", ["none", "device_store", "browser_only", "device_and_browser"],
         "Where the inspection root certificate has been installed on clients."),
        ("min_version", ["tls1_0", "tls1_1", "tls1_2", "tls1_3"], "Lowest protocol version accepted."),
        ("cipher_family", ["legacy_cbc", "aead_gcm", "aead_chacha", "mixed"],
         "Cipher suites offered; mixed offers legacy and AEAD suites."),
        ("cert_key_type", ["rsa2048", "rsa4096", "ecdsa_p256", "ecdsa_p384"],
         "Key type of the inspection issuing certificate."),
        ("session_reuse", ["off", "session_id", "tickets", "tickets_shared"],
         "How TLS sessions are resumed; tickets_shared shares the ticket keys between inspection nodes."),
        ("node_layout", ["single", "active_standby", "active_active", "per_site"],
         "How many inspection nodes answer clients at the same time."),
     ]),
    ("idp", "identity provider (single sign-on)",
     "The identity provider that signs users in.", [
        ("protocol", ["saml", "oidc", "ldap", "cert"], "Sign-in protocol the identity provider offers to the gateway."),
        ("name_id", ["email", "principal_name", "short_login", "employee_no"],
         "User attribute the identity provider sends as the subject."),
        ("assertion_ttl", ["60s", "300s", "900s", "3600s"], "Validity period of a sign-in assertion."),
        ("signing_alg", ["rsa_sha1", "rsa_sha256", "ecdsa_sha256", "rsa_sha512"],
         "Algorithm used to sign assertions and tokens."),
        ("binding", ["http_post", "http_redirect", "artifact", "device_code"],
         "How the sign-in response is carried back."),
        ("session_cookie", ["none", "session_only", "persistent_8h", "persistent_24h"],
         "Whether and how long the identity provider keeps a sign-in session."),
     ]),
    ("ntp", "time synchronization",
     "The time service that the site systems and the on-site connector synchronize to.", [
        ("source", ["internal_ref", "gateway_time", "external_pool", "local_clock"],
         "Where the time service takes its time from; gateway_time and external_pool are outside the site."),
        ("transport", ["udp_123", "tcp_4460_secured", "broadcast", "http_date"],
         "How time is requested from the source."),
        ("max_skew", ["1s", "30s", "300s", "unbounded"], "Largest clock offset the service tolerates before alarming."),
        ("auth", ["none", "symmetric_key", "autokey", "secured_cookie"],
         "How time replies are authenticated."),
     ]),
    ("directory", "directory and user groups",
     "The directory that holds users and groups and is synchronized to the gateway.", [
        ("sync_protocol", ["ldap", "ldaps", "scim", "csv_drop"], "How users and groups are synchronized to the gateway."),
        ("user_key", ["email", "principal_name", "short_login", "employee_no"],
         "Attribute that identifies a user in the synchronized data."),
        ("group_scope", ["flat", "nested", "dynamic", "ou_based"], "Shape of the groups that are synchronized."),
        ("sync_interval", ["15m", "1h", "6h", "24h"], "How often the synchronization runs."),
        ("charset", ["utf8", "utf16", "latin1", "ascii_fold"], "Character encoding of the synchronized records."),
     ]),
    ("agent", "endpoint agent",
     "The gateway's agent program installed on user devices.", [
        ("enroll_mode", ["token", "sso", "cert", "device_code"], "How a device enrolls its agent."),
        ("session_mode", ["single", "resumable", "mux", "sticky_node"],
         "Kind of session the agent keeps with the relay (Velquor Gate term)."),
        ("keepalive", ["20s", "60s", "300s", "900s"], "Interval between the agent's keepalive messages."),
        ("trust_store", ["os_store", "bundled", "pinned_gateway", "none"],
         "Which certificate issuers the agent trusts."),
        ("identity_attr", ["email", "principal_name", "short_login", "employee_no"],
         "User attribute the agent reports for the signed-in user."),
     ]),
    ("logs", "log forwarding",
     "Forwarding of gateway logs to the site's log collector.", [
        ("transport", ["syslog_udp_514", "syslog_tcp_6514", "https_443", "vq_stream_9143"],
         "How log records travel to the collector; vq_stream_9143 is the Velquor Gate stream transport."),
        ("format", ["flat_kv", "tree_json", "packed_bin", "line_json"], "Record format the collector parses."),
        ("compression", ["none", "gzip", "zstd", "vq_pack"], "Compression of the record payload."),
        ("ack_mode", ["none_ack", "per_record_ack", "batch_ack", "window_ack"],
         "How the collector acknowledges what it has received."),
        ("time_field", ["local", "utc", "epoch", "none"], "How the record time is written."),
     ]),
]

SYSTEM_IDS = [s[0] for s in SYSTEMS]
OTHER_SYSTEMS = [s for s in SYSTEM_IDS if s != GATEWAY]
ROLE = {s[0]: s[1] for s in SYSTEMS}
SYSTEM_DESC = {s[0]: s[2] for s in SYSTEMS}
DOMAIN = {}          # "<system>.<setting>" -> [values]
SETTING_DESC = {}
SETTINGS_OF = {}     # system -> ["<system>.<setting>"]
for _sid, _role, _desc, _settings in SYSTEMS:
    SETTINGS_OF[_sid] = []
    for _name, _values, _sdesc in _settings:
        _key = "%s.%s" % (_sid, _name)
        DOMAIN[_key] = list(_values)
        SETTING_DESC[_key] = _sdesc
        SETTINGS_OF[_sid].append(_key)
ALL_SETTINGS = [k for s in SYSTEM_IDS for k in SETTINGS_OF[s]]
ORDER = {k: i for i, k in enumerate(ALL_SETTINGS)}


def system_of(setting):
    return setting.split(".", 1)[0]


# The checks ("tests") an operator can run. Each rule breaks exactly one of them. HOME: the system that must be
# present for the check to exist.
SERVICES = [
    ("link", "uplink link-state check", "uplink"),
    ("l2", "uplink frame-exchange check", "uplink"),
    ("path", "IP path check to the relay address", "router"),
    ("tunnel", "site tunnel check", "router"),
    ("dns", "name resolution check", "dns"),
    ("time", "clock synchronization check", "ntp"),
    ("relay", "relay session check", "gateway"),
    ("tlsi", "TLS inspection trust check", "tls"),
    ("web", "web access check through the gateway", "gateway"),
    ("sso", "single sign-on check", "idp"),
    ("dirsync", "directory synchronization check", "directory"),
    ("policy", "group policy assignment check", "gateway"),
    ("agent", "endpoint agent enrollment check", "agent"),
    ("logs", "log delivery check", "logs"),
]
SERVICE_IDS = [s[0] for s in SERVICES]
TEST_NAME = {s[0]: s[1] for s in SERVICES}
SERVICE_HOME = {s[0]: s[2] for s in SERVICES}
