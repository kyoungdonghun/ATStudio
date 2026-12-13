"""WI071 Windows peer. Enrolled and protected WI062 seed inputs only."""
import secrets

if __package__:
    from . import point_link as link, point_owner_pc as pc
else:
    import point_link as link
    import point_owner_pc as pc


def serve(*, reader, writer, key_root, receipts, java, classes, public_der, enrollment,
          repository, expiry, required_until, prior, allow_open):
    """Use the existing trusted binary SSH streams. Never parse progress logs as frames."""
    send, receive = link.channel(reader, writer)
    nonce = secrets.token_hex(32)
    approval = link.plan(repository, prior, expiry, required_until)
    link.p.need(type(public_der) is bytes and len(public_der) == 44 and enrollment[0] == -1
                and callable(allow_open), "LINK_PC")
    link.owner.frame(send, "WI071/1", nonce, approval, public_der.hex())
    echoed, stamp, proof, domain = link.owner.read(receive, "point", 4)
    link.valid_proof(proof)
    policy = link.h.Policy(repository, proof["ledger"], proof["seal"], public_der, expiry)
    link.p.need((echoed, stamp, domain) == (nonce, approval, policy.domain()), "LINK_PC_PLAN")
    link.owner.frame(send, "accepted", nonce, domain)
    return pc.serve(send, receive, key_root, receipts, java, classes, public_der, enrollment, repository,
                    expiry, prior, proof, allow_open)
