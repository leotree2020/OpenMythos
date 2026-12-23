SANDBOX：不是证据

# Velquor Gate integration settings guide (exam_v1; fictional)

Everything in this guide is invented for an exam. A setting is written <system>.<setting>.

## Checks

- uplink link-state check (needs the system uplink)
- uplink frame-exchange check (needs the system uplink)
- IP path check to the relay address (needs the system router)
- site tunnel check (needs the system router)
- name resolution check (needs the system dns)
- clock synchronization check (needs the system ntp)
- relay session check (needs the system gateway)
- TLS inspection trust check (needs the system tls)
- web access check through the gateway (needs the system gateway)
- single sign-on check (needs the system idp)
- directory synchronization check (needs the system directory)
- group policy assignment check (needs the system gateway)
- endpoint agent enrollment check (needs the system agent)
- log delivery check (needs the system logs)

## gateway - secure gateway (the product being deployed)

The Velquor Gate tenant and its on-site connector. These are the settings on the gateway side.

- `gateway.connector_port`: Which physical port class of the on-site connector is cabled to the uplink switch. Values: p1, p2, p3, p4.
- `gateway.tunnel_proto`: Encapsulation the gateway uses for the site tunnel. Values: ipsec_esp, gre, udp_encap, tls_wrap.
- `gateway.relay_lane`: Relay lane of the tenant: a Velquor Gate term for the family of relay nodes and transports in use. Values: amber, cobalt, slate, umber.
- `gateway.steering_mode`: How user traffic is steered to the gateway: site tunnel, PAC file, endpoint agent or DNS redirection. Values: tunnel, pac, agent, dns_redirect.
- `gateway.auth_method`: How the gateway authenticates users. Values: saml, oidc, ldap_bind, cert_auth.
- `gateway.inspect_tier`: Licensed TLS inspection tier (Velquor Gate term). Values: glass, frost, shade, veil.
- `gateway.log_stream`: Type of log stream the gateway emits (Velquor Gate term). Values: s_flat, s_tree, s_pack, s_line.
- `gateway.seat_ring`: Seat ring of the tenant: a Velquor Gate term for how user seats are identified and grouped. Values: ring_a, ring_b, ring_c, ring_d.

## uplink - uplink switch port

The switch port that the on-site connector and the site router's WAN side are cabled to.

- `uplink.port_speed`: Speed setting of the switch port. Values: 100m, 1g, 10g, auto.
- `uplink.duplex`: Duplex setting of the switch port. Values: half, full, auto.
- `uplink.media`: Physical medium plugged into the switch port. Values: copper, fiber_sr, fiber_lr, dac.
- `uplink.vlan_mode`: How the port handles VLAN tags for the router's traffic. Values: access, trunk_tagged, trunk_native, double_tagged.
- `uplink.frame_mtu`: Largest frame payload the port accepts, in bytes. Values: 1500, 1600, 9000, 9216.
- `uplink.port_guard`: Limit on how many source hardware addresses the port accepts. Values: off, mac_limit_1, mac_limit_2, mac_limit_4.
- `uplink.edge_mode`: Spanning-tree role of the port: ordinary port, edge port, edge port that shuts on a bridge protocol frame, or edge port that ignores such frames. Values: normal, edge, edge_bpdu_guard, edge_bpdu_filter.

## router - site router and tunnel endpoint

The site router: its WAN interface towards the uplink switch, the tunnel to the gateway and the routes.

- `router.wan_speed`: Speed setting of the WAN interface. Values: 100m, 1g, 10g, auto.
- `router.wan_duplex`: Duplex setting of the WAN interface. Values: half, full, auto.
- `router.wan_media`: Physical medium of the WAN interface. Values: copper, fiber_sr, fiber_lr, dac.
- `router.wan_tagging`: VLAN tagging the WAN interface puts on its frames. Values: untagged, dot1q, dot1ad_double, priority_only.
- `router.encap`: Encapsulation of the tunnel to the gateway. Values: ipsec_esp, gre, udp_encap, tls_wrap.
- `router.tunnel_mtu`: IP MTU configured on the tunnel interface, in bytes. Values: 1380, 1400, 1476, 1500.
- `router.route_mode`: Which traffic the router sends into the tunnel. Values: default_via_tunnel, policy_route, split_prefix, none.
- `router.peer_route`: How the router reaches the outer address of the tunnel peer. Values: static_via_wan, dynamic_via_wan, follows_default, none.

## firewall - perimeter firewall

The firewall between the site and the internet.

- `firewall.tunnel_permit`: What the single outbound rule reserved for the site tunnel permits. Values: ip_proto_50, ip_proto_47, udp_4500, tcp_443.
- `firewall.relay_prefix`: Destination prefix the firewall permits for gateway relay traffic. Values: 203.0.113.0/26, 203.0.113.64/26, 203.0.113.128/26, 203.0.113.192/26.
- `firewall.egress_tcp_set`: Outbound TCP destination ports that are permitted. Values: 80_443, 80_443_7443, 80_443_8843, 80_443_7443_8843.
- `firewall.egress_udp_set`: Outbound UDP destination ports that are permitted. Values: 53, 53_123, 53_9143, 53_123_9143.
- `firewall.state_timeout`: Idle time after which the firewall forgets a connection. Values: 30s, 120s, 600s, 3600s.
- `firewall.mss_clamp`: Value to which the firewall rewrites the TCP maximum segment size of new connections, in bytes. Values: 1340, 1360, 1436, 1460.
- `firewall.icmp_policy`: Which ICMP messages the firewall lets through. Values: block_all, allow_echo, allow_unreachable, allow_all.
- `firewall.src_nat`: Source address translation applied to outbound traffic; hide_pool and port_preserve translate ports. Values: none, hide_pool, static_1to1, port_preserve.

## dns - DNS resolver

The internal DNS resolver used by clients and servers of the site.

- `dns.resolver_mode`: Where the resolver sends queries it cannot answer itself. Values: internal_only, forward_to_gateway, conditional_forward, public_forward.
- `dns.relay_zone_rule`: Special handling of the zone that holds the gateway relay names; local_override means static local records. Values: none, forward, stub, local_override.
- `dns.pac_host_record`: Which host record for PAC file delivery exists on the resolver. Values: none, wpad_name, custom_name, wildcard.
- `dns.dnssec_validation`: How the resolver treats answers that fail signature validation. Values: off, permissive, strict, strict_local_anchor.
- `dns.response_filter`: Filtering the resolver applies to answers. Values: none, block_new_domains, rebind_protection, private_answer_strip.

## proxy - web proxy and PAC

The existing web proxy and the PAC file handed to browsers.

- `proxy.proxy_mode`: How the proxy receives traffic; chained means it forwards to the gateway as its parent. Values: explicit, transparent, chained, none.
- `proxy.pac_delivery`: How browsers find the PAC file. Values: wpad_dns, wpad_dhcp, static_url, none.
- `proxy.pac_rule`: What the PAC file tells browsers to do. Values: all_direct, all_to_gateway, gateway_except_internal, internal_only_proxy.
- `proxy.upstream_auth`: How the proxy authenticates users. Values: none, basic, negotiate, header_token.
- `proxy.connect_ports`: Destination ports for which the proxy accepts CONNECT requests. Values: 443_only, 443_7443, 443_8843, any.
- `proxy.user_header_attr`: User attribute the proxy forwards in its identity header. Values: email, principal_name, short_login, employee_no.

## tls - TLS inspection and certificates

TLS inspection of web traffic and the certificates it uses.

- `tls.inspection`: Scope of TLS inspection; bypass_list means inspection is configured but every destination is exempt. Values: off, selective, full, bypass_list.
- `tls.root_ca_deploy`: Where the inspection root certificate has been installed on clients. Values: none, device_store, browser_only, device_and_browser.
- `tls.min_version`: Lowest protocol version accepted. Values: tls1_0, tls1_1, tls1_2, tls1_3.
- `tls.cipher_family`: Cipher suites offered; mixed offers legacy and AEAD suites. Values: legacy_cbc, aead_gcm, aead_chacha, mixed.
- `tls.cert_key_type`: Key type of the inspection issuing certificate. Values: rsa2048, rsa4096, ecdsa_p256, ecdsa_p384.
- `tls.session_reuse`: How TLS sessions are resumed; tickets_shared shares the ticket keys between inspection nodes. Values: off, session_id, tickets, tickets_shared.
- `tls.node_layout`: How many inspection nodes answer clients at the same time. Values: single, active_standby, active_active, per_site.

## idp - identity provider (single sign-on)

The identity provider that signs users in.

- `idp.protocol`: Sign-in protocol the identity provider offers to the gateway. Values: saml, oidc, ldap, cert.
- `idp.name_id`: User attribute the identity provider sends as the subject. Values: email, principal_name, short_login, employee_no.
- `idp.assertion_ttl`: Validity period of a sign-in assertion. Values: 60s, 300s, 900s, 3600s.
- `idp.signing_alg`: Algorithm used to sign assertions and tokens. Values: rsa_sha1, rsa_sha256, ecdsa_sha256, rsa_sha512.
- `idp.binding`: How the sign-in response is carried back. Values: http_post, http_redirect, artifact, device_code.
- `idp.session_cookie`: Whether and how long the identity provider keeps a sign-in session. Values: none, session_only, persistent_8h, persistent_24h.

## ntp - time synchronization

The time service that the site systems and the on-site connector synchronize to.

- `ntp.source`: Where the time service takes its time from; gateway_time and external_pool are outside the site. Values: internal_ref, gateway_time, external_pool, local_clock.
- `ntp.transport`: How time is requested from the source. Values: udp_123, tcp_4460_secured, broadcast, http_date.
- `ntp.max_skew`: Largest clock offset the service tolerates before alarming. Values: 1s, 30s, 300s, unbounded.
- `ntp.auth`: How time replies are authenticated. Values: none, symmetric_key, autokey, secured_cookie.

## directory - directory and user groups

The directory that holds users and groups and is synchronized to the gateway.

- `directory.sync_protocol`: How users and groups are synchronized to the gateway. Values: ldap, ldaps, scim, csv_drop.
- `directory.user_key`: Attribute that identifies a user in the synchronized data. Values: email, principal_name, short_login, employee_no.
- `directory.group_scope`: Shape of the groups that are synchronized. Values: flat, nested, dynamic, ou_based.
- `directory.sync_interval`: How often the synchronization runs. Values: 15m, 1h, 6h, 24h.
- `directory.charset`: Character encoding of the synchronized records. Values: utf8, utf16, latin1, ascii_fold.

## agent - endpoint agent

The gateway's agent program installed on user devices.

- `agent.enroll_mode`: How a device enrolls its agent. Values: token, sso, cert, device_code.
- `agent.session_mode`: Kind of session the agent keeps with the relay (Velquor Gate term). Values: single, resumable, mux, sticky_node.
- `agent.keepalive`: Interval between the agent's keepalive messages. Values: 20s, 60s, 300s, 900s.
- `agent.trust_store`: Which certificate issuers the agent trusts. Values: os_store, bundled, pinned_gateway, none.
- `agent.identity_attr`: User attribute the agent reports for the signed-in user. Values: email, principal_name, short_login, employee_no.

## logs - log forwarding

Forwarding of gateway logs to the site's log collector.

- `logs.transport`: How log records travel to the collector; vq_stream_9143 is the Velquor Gate stream transport. Values: syslog_udp_514, syslog_tcp_6514, https_443, vq_stream_9143.
- `logs.format`: Record format the collector parses. Values: flat_kv, tree_json, packed_bin, line_json.
- `logs.compression`: Compression of the record payload. Values: none, gzip, zstd, vq_pack.
- `logs.ack_mode`: How the collector acknowledges what it has received. Values: none_ack, per_record_ack, batch_ack, window_ack.
- `logs.time_field`: How the record time is written. Values: local, utc, epoch, none.
