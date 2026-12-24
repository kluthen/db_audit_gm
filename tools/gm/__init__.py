"""gmctl: the GM's host-side command (master spec 11).

Python 3, standard library plus PyYAML. Modules:

- `model`      loading and checking a scenario (completeness, catalog references);
- `localimpl`  the local implementation's files, names, labels and state (capture W2-A);
- `fit`        the capacity check and `implementation.yaml`;
- `render`     the stack file, the envelope files, the shift and the scheduler's files;
- `docker`     the Docker command line, aimed at the playground's hosts (v0.3: per-host
               contexts, the image copy);
- `state`      `gmctl status` (and `--set`, the GM-recorded stages), and
               recording a failed setup step;
- `deploy`     swarm check, credentials, labelled configs and secrets, the stack;
- `execnode`   `exec` (a script into a node's `sh -s`) and `logs`;
- `inject`     `load-data` and `inject`, the setup steps after deployment;
- `aging`      `start-load`, `inject --at`, the host timers, the outages, the
               early and hand-over checks, `status`'s aging lines (v0.3);
- `fill`       `fill`, a fake game's past run in minutes on one virtual clock (v0.6);
- `history`    `history`, a fake game's Prometheus past forged, imported and joined
               to the tail, and the seam check (v0.6);
- `checks`     `validate` and `check`, the evaluation's live evidence;
- `snapshot`   the hand-over snapshot, each volume by its brick's method (v0.3);
- `restart`    the whole-game restart, from the snapshot or with no history (v0.3);
- `requests`   the request machinery: kinds, their spools, the claim, the events and
               the state file written back, kind-agnostic (v1.1);
- `provider`   `provider`, Fogbank Cloud's provider: the first kind of request, its
               loop, actions and unit (v1.1);
- `panel`      `panel`, the control panel's loop: the second kind of request, its
               presses, state file, press log and unit (v1.2);
- `teardown`   removing everything carrying the game's label.
- `compose`    `compose`, merging the composed domains' producer fragments into the
               scenario folder, at design time (v0.5).
- `catalogue`  `catalogue`, the engine catalogue `bricks/CATALOGUE.md`, generated
               from the catalog's bricks and faults (v1.2).
- `engines`    `engine list` and `engine show`, the versions of each brick, their files,
               images, pins and checks (v1.4.1).
- `engineadd`  `engine add`, `engine test` and `engine list --newer`: a version from its
               number to a tested, committed file (v1.4.1).
- `sources`    the publishers `engineadd` asks: an APT repository, GitHub releases, the
               end of life (v1.4.1).
- `runner`     runs `engine add` and `test`'s commands, logs them, handles an
               interruption, keeps a second run out (v1.4.1).
- `gitrepo`    the repository a version is committed in (v1.4.1).
- `images`     whether Docker is free; the images a run builds and takes back (v1.4.1).
- `mapping`    `mapping render` and `mapping reference`, a schema mission's
               handouts and expected figures (v1.2).

Every subcommand prints a readable result and exits non-zero on failure.
"""

import argparse
import sys


def _scenario_args(parser):
    parser.add_argument("scenario_dir", metavar="<scenario-dir>",
                        help="the scenario folder (holds scenario.yaml)")
    parser.add_argument("--playground", required=True, metavar="<name>",
                        help="playground slug: local/<name>/ in the scenario folder")


# Options shared by several subcommands (capture W3-b, D183).
OVERLAY_RANGE_HELP = {
    "fit": "the range a game on several hosts takes its overlay's /24 from, written to "
           "playground.yaml (IPv4, /8 to /24, inside 10/8, 172.16/12 or 192.168/16; kept by a "
           "re-fit without it; never declared: 10.20.0.0/16)",
    "deploy": "this run's overlay range in place of the playground's (same rules as fit's)",
    "restart": "this run's overlay range in place of the playground's (same rules as fit's)",
}


def _overlay_range_arg(parser, command):
    parser.add_argument("--overlay-range", metavar="<cidr>", help=OVERLAY_RANGE_HELP[command])


def _cmd_compose(args):
    from . import compose
    result = compose.compose(args.scenario_dir, check=args.check)
    print(result.text())
    return 1 if args.check and result.differing else 0


def _cmd_catalogue(args):
    from . import catalogue
    result = catalogue.catalogue(check=args.check)
    print(result.text())
    return 1 if args.check and result.stale else 0


def _cmd_engine_list(args):
    from . import engineadd, engines, model
    if args.newer:
        text, complete = engineadd.newer_text(args.brick)
        print(text)
        return 0 if complete else 1
    print(engines.list_text(engines.load_bricks(model.REPO_ROOT, args.brick)))
    return 0


def _cmd_engine_show(args):
    from . import engines, model
    engines.brick_ids(model.REPO_ROOT, args.brick)      # an unknown one: names those there are
    found, _ = model.find_brick(args.brick)
    engines.choose_version(found, args.engine, args.pair)
    print(engines.show_text(found))
    return 0


def _cmd_engine_add(args):
    from . import engineadd
    engineadd.add(args.brick, args.engine, args.release)
    return 0


def _cmd_engine_test(args):
    from . import engineadd
    engineadd.test(args.brick, args.engine)
    return 0


def _cmd_mapping(args):
    from . import mapping
    if args.action == "render":
        print(mapping.render(args.scenario_dir).text())
        return 0
    print(mapping.reference(args.scenario_dir, args.playground, changes=args.change).text())
    return 0


def _cmd_fit(args):
    from . import fit
    result = fit.fit(args.scenario_dir, args.playground, endpoint=args.endpoint,
                     cpu=args.cpu, memory=args.memory, disk=args.disk, hosts=args.host,
                     mapping=args.map, overlay_range=args.overlay_range,
                     reservation_ratio=args.reservation_ratio,
                     request_limits=args.request_limits)
    print(result.text())
    return 0 if result.ok else 1


def _cmd_render(args):
    from . import render
    print(render.render(args.scenario_dir, args.playground, handover=args.handover,
                        test_leave_out=args.test_leave_out, aging=args.aging,
                        test_tail_floor=args.test_tail_floor,
                        test_hand_run=args.test_hand_run).text())
    return 0


def _cmd_deploy(args):
    from . import deploy
    print(deploy.deploy(args.scenario_dir, args.playground, init_swarm=args.init_swarm,
                        timeout=args.timeout, overlay_range=args.overlay_range).text())
    return 0


def _cmd_status(args):
    from . import localimpl, state
    ldir = localimpl.local_dir(args.scenario_dir, args.playground)
    if args.set and not state.set_gm_stage(ldir, args.set):
        print(f"Already at stage {args.set}: nothing changed.")
    print(state.status_text(ldir))
    return 0


def _cmd_load_data(args):
    from . import inject
    print(inject.load_data(args.scenario_dir, args.playground, timeout=args.timeout).text())
    return 0


def _cmd_inject(args):
    from . import inject
    from .model import GmError
    if args.at is not None or args.instance is not None:
        if args.at is None or args.instance is None:
            raise GmError("--at and --instance go together: --at <UTC instant>|now "
                          "--instance <id>")
        from . import aging
        result = aging.inject_at(args.scenario_dir, args.playground, args.at, args.instance,
                                 timeout=args.timeout)
        print(result.text())
        return 0 if result.ok else 1
    print(inject.inject(args.scenario_dir, args.playground, timeout=args.timeout).text())
    return 0


def _cmd_start_load(args):
    from . import aging
    result = aging.start_load(args.scenario_dir, args.playground,
                              test_aging_minimum=args.test_aging_minimum)
    print(result.text())
    return 0 if result.ok else 1


def _cmd_fill(args):
    from . import fill
    result = fill.fill(args.scenario_dir, args.playground)
    print(result.text())
    return 0 if result.ok else 1


def _cmd_history(args):
    from . import aging, history
    try:
        result = history.run(args.scenario_dir, args.playground, check_seam=args.check_seam)
    except aging.TimerRefused as exc:      # a stale timer: exit 1, nothing recorded (W2 item 5)
        print(f"gmctl history: {exc}", file=sys.stderr)
        return 1
    print(result.text())
    return result.exit_code


def _cmd_clean_restart(args):
    from . import cleanrestart
    result = cleanrestart.clean_restart(args.scenario_dir, args.playground)
    print(result.text())
    return 0 if result.ok else 1


def _cmd_snapshot(args):
    from . import snapshot
    result = snapshot.take(args.scenario_dir, args.playground)
    print(result.text())
    return 0 if result.ok else 1


def _cmd_restart(args):
    from . import restart
    print(restart.restart(args.scenario_dir, args.playground, args.confirmation,
                          timeout=args.timeout, overlay_range=args.overlay_range).text())
    return 0


def _evaluation(args, run):
    """validate and check: exit 0/1/2 from the result; a refusal (nothing
    run, the result unknown) exits 2, not 1, which would read as red or
    present (capture W3-A)."""
    from .aging import TimerRefused
    from .checks import ERROR
    from .model import GmError, IncompleteScenario
    try:
        result = run(args.scenario_dir, args.playground)
    except TimerRefused:
        raise
    except IncompleteScenario as exc:
        print(exc.report())
        print(f"gmctl {args.command}: refused: the scenario is incomplete "
              f"({len(exc.missing)} missing item(s))", file=sys.stderr)
        return ERROR
    except GmError as exc:
        print(f"gmctl {args.command}: {exc}", file=sys.stderr)
        return ERROR
    print(result.text())
    return result.exit_code


def _cmd_validate(args):
    from . import checks
    return _evaluation(args, checks.validate)


def _cmd_check(args):
    from . import checks
    if not (args.early_check or args.handover_check):
        return _evaluation(args, lambda d, pg: checks.check(
            d, pg, instances=args.instance or None, since=args.since,
            changes=args.change or None))
    from . import aging
    kind = aging.EARLY_CHECK if args.early_check else aging.HANDOVER_CHECK
    if args.since is not None or args.instance or args.change:
        print(f"gmctl check: --since, --instance and --change are not for --{kind}: it checks "
              "every planted fault from its planting (master spec 12.1)", file=sys.stderr)
        return checks.ERROR
    try:
        return _evaluation(args, lambda d, pg: aging.run_check(d, pg, kind))
    except aging.TimerRefused as exc:      # a stale timer: exit 1, nothing recorded (W2 item 5)
        print(f"gmctl check: {exc}", file=sys.stderr)
        return 1


def _cmd_exec(args):
    from . import execnode, localimpl
    from .model import GmError
    try:
        result = execnode.exec_node(
            localimpl.local_dir(args.scenario_dir, args.playground), args.node, args.user,
            stdin=sys.stdin.buffer, env=execnode.parse_env(args.env), capture=False)
    except GmError as exc:
        print(f"gmctl exec: {exc}", file=sys.stderr)
        return execnode.CANNOT_RUN
    return result.returncode


def _cmd_logs(args):
    from . import execnode, localimpl
    return execnode.logs(localimpl.local_dir(args.scenario_dir, args.playground), args.node,
                         tail=args.tail, follow=args.follow)


def _cmd_panel(args):
    from . import panel
    if args.action == "run":
        return panel.run(args.scenario_dir, args.playground)
    if args.action == "status":
        print(panel.status_text(args.scenario_dir, args.playground))
        return 0
    unit = panel.stop(args.scenario_dir, args.playground)
    print(f"Unit {unit} stopped (systemctl --user start {unit} starts it again; gmctl "
          "teardown removes it).")
    return 0


def _cmd_provider(args):
    from . import provider
    if args.action == "run":
        return provider.run(args.scenario_dir, args.playground)
    if args.action == "status":
        print(provider.status_text(args.scenario_dir, args.playground))
        return 0
    if args.action == "stop":
        unit = provider.stop(args.scenario_dir, args.playground)
        print(f"Unit {unit} stopped (systemctl --user start {unit} starts it again; gmctl "
              "teardown removes it).")
        return 0
    if args.action == "apply":
        ident, event = provider.apply(args.scenario_dir, args.playground, args.server, args.type,
                                      timeout=args.timeout)
    else:
        ident, event = provider.params(args.scenario_dir, args.playground, args.server,
                                       args.file, timeout=args.timeout)
    if event is None:
        print(f"request {ident}: no outcome within {args.timeout} s (it waits in the GM-side "
              "spool or its server's queue; gmctl provider status)", file=sys.stderr)
        return 1
    print(f"request {ident}: {provider.outcome_text(event)}")
    return 0 if event.get("outcome") == "done" else 1


def _cmd_teardown(args):
    from . import teardown
    print(teardown.teardown(args.scenario_dir, args.playground, reason=args.reason).text())
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="gmctl", description="db_audit_gm host-side operations (master spec 11).")
    sub = parser.add_subparsers(dest="command", metavar="<subcommand>")
    sub.required = True

    p = sub.add_parser("compose", help="merge the scenario's domains' producer fragments into "
                                       "nodes/<node>/, at design time (no playground)")
    p.add_argument("scenario_dir", metavar="<scenario-dir>")
    p.add_argument("--check", action="store_true",
                   help="write nothing; exit 1 when a file compose writes would differ")
    p.set_defaults(func=_cmd_compose)

    p = sub.add_parser("catalogue", help="write bricks/CATALOGUE.md, the engine catalogue "
                                         "(v1.2 master spec 5.7), at design time")
    p.add_argument("--check", action="store_true",
                   help="write nothing; exit 1 when bricks/CATALOGUE.md is stale")
    p.set_defaults(func=_cmd_catalogue)

    p = sub.add_parser("engine", help="the versions the catalog's bricks serve, and adding one "
                                      "(no playground)")
    actions = p.add_subparsers(dest="action", metavar="<action>")
    actions.required = True
    a = actions.add_parser("list", help="each brick's versions, the publisher's support, what "
                                        "proves them, and which may be added")
    a.add_argument("brick", nargs="?", metavar="<brick>", help="one brick (postgres)")
    a.add_argument("--newer", action="store_true",
                   help="ask each publisher whether it has a newer release (exit 1 when one "
                        "could not be read)")
    a.set_defaults(func=_cmd_engine_list)
    a = actions.add_parser("add", help="add a version to a brick by its recipe: resolve its "
                                       "release, build, run the brick's test, commit its file; "
                                       "never pushes")
    a.add_argument("brick", metavar="<brick>")
    a.add_argument("engine", metavar="<engine>", help="the version, in the recipe's range (15)")
    a.add_argument("--release", metavar="<release>",
                   help="this exact release (15.20), not the newest; replaces the one there")
    a.set_defaults(func=_cmd_engine_add)
    a = actions.add_parser("test", help="run the brick's test again on one of its versions, and "
                                        "record it on this brick version")
    a.add_argument("brick", metavar="<brick>")
    a.add_argument("engine", metavar="<engine>", help="a version of the brick (15)")
    a.set_defaults(func=_cmd_engine_test)
    a = actions.add_parser("show", help="one version of a brick as NAME=value lines, quoted for "
                                        "a shell's eval; proven or not")
    a.add_argument("brick", metavar="<brick>")
    a.add_argument("engine", metavar="<engine>", help="a version of the brick (19)")
    a.add_argument("--pair", metavar="<engine>", help="the second version of an upgrade image")
    a.set_defaults(func=_cmd_engine_show)

    p = sub.add_parser("mapping", help="a schema mission's mapping: its players' handouts and "
                                       "the reference migration's expected figures")
    actions = p.add_subparsers(dest="action", metavar="<action>")
    actions.required = True
    a = actions.add_parser("render", help="write each mapping/v<n>.yaml's Markdown handout and "
                                          "print what each revision changed, at design time "
                                          "(no playground)")
    a.add_argument("scenario_dir", metavar="<scenario-dir>",
                   help="the scenario folder (holds scenario.yaml)")
    a = actions.add_parser("reference", help="run the reference migration of the last mapping "
                                             "in the scratch database gm_reference on the "
                                             "change's from node, its figures appended to "
                                             "reference-<change>.yaml (from stage data-loaded)")
    _scenario_args(a)
    a.add_argument("--change", action="append", default=[], metavar="<id>",
                   help="this schema-mapping change only (repeatable; default every one)")
    p.set_defaults(func=_cmd_mapping)

    p = sub.add_parser("fit", help="check a scenario against a declared playground and "
                                   "write its local implementation")
    _scenario_args(p)
    p.add_argument("--endpoint", metavar="<url>",
                   help="Docker endpoint, e.g. ssh://user@host (default: local engine)")
    p.add_argument("--cpu", metavar="N", help="playground CPUs")
    p.add_argument("--memory", metavar="SIZE", help="playground memory (8G)")
    p.add_argument("--disk", metavar="SIZE", help="playground disk (40G)")
    p.add_argument("--host", action="append", default=[],
                   metavar="<name>[,manager][,shared][,endpoint=<url>],cpu=N,memory=SIZE,"
                           "disk=SIZE",
                   help="a host of the playground, by its swarm node name, memory at what it "
                        "has available (repeatable; replaces the whole host list; exactly one "
                        "manager; shared: it carries other applications, and no node that "
                        "may exhaust its memory goes on it; no endpoint: the local engine)")
    p.add_argument("--map", action="append", default=[], metavar="<designed host>=<host>",
                   help="place the scenario's designed host on a declared host (repeatable; "
                        "replaces the whole mapping; implied on one host)")
    _overlay_range_arg(p, "fit")
    p.add_argument("--reservation-ratio", metavar="<ratio>",
                   help="a Fogbank server's reservations as a share of its type's limits, "
                        "above 0 and at most 1 (default 0.5; recorded in implementation.yaml)")
    p.add_argument("--request-limits", choices=("on", "off"), default="off",
                   help="the players' request limits, for a game at risk (a bastion reachable "
                        "beyond a trusted network): on or off (default off; recorded in "
                        "implementation.yaml; refused on a scenario without servers and "
                        "without a control panel)")
    p.set_defaults(func=_cmd_fit)

    p = sub.add_parser("render", help="write the stack file, the envelope files and the "
                                      "scheduler's files, shifted for the planned hand-over")
    _scenario_args(p)
    p.add_argument("--handover", metavar="<UTC date and hour>",
                   help="the planned hand-over, YYYY-MM-DDTHH:00Z (2026-10-27T14:00Z); "
                        "required with scheduler nodes")
    p.add_argument("--aging", choices=("real", "fake"), default="real",
                   help="real (the default): the load ages the game from T0; fake: the "
                        "timeline of a fake game (virtual T0, anchor, tail), its restart "
                        "record, the monitoring at zero until gmctl clean-restart")
    p.add_argument("--test-leave-out", metavar="<id>[,<id>...]", help=argparse.SUPPRESS)
    p.add_argument("--test-tail-floor", metavar="<duration>", help=argparse.SUPPRESS)
    p.add_argument("--test-hand-run", metavar="<id>[,<id>...]", help=argparse.SUPPRESS)
    p.set_defaults(func=_cmd_render)

    p = sub.add_parser("deploy", help="create the game's credentials, configs and secrets, "
                                      "deploy its stack and wait for health checks")
    _scenario_args(p)
    p.add_argument("--init-swarm", action="store_true",
                   help="run docker swarm init if the engine is not part of a swarm")
    p.add_argument("--timeout", type=int, default=300, metavar="SECONDS",
                   help="how long to wait for health checks (default 300)")
    _overlay_range_arg(p, "deploy")
    p.set_defaults(func=_cmd_deploy)

    p = sub.add_parser("load-data", help="stream each node's data/<node>.sql into it "
                                         "(psql as postgres), after deployment")
    _scenario_args(p)
    p.add_argument("--timeout", type=int, metavar="SECONDS",
                   help="limit for each node's load (default: none)")
    p.set_defaults(func=_cmd_load_data)

    p = sub.add_parser("inject", help="plant the state faults: run each one's inject/ "
                                      "scripts on its node, after the data load (with "
                                      "scheduler nodes, those due at T0); with --at and "
                                      "--instance, one state fault during the aging")
    _scenario_args(p)
    p.add_argument("--timeout", type=int, metavar="SECONDS",
                   help="limit for each script (default: none)")
    p.add_argument("--at", metavar="<UTC instant>|now",
                   help="at stage load-started: schedule the instance's planting at "
                        "YYYY-MM-DDTHH:MMZ (a host timer), or plant it now")
    p.add_argument("--instance", metavar="<id>", help="the state fault instance --at plants")
    p.set_defaults(func=_cmd_inject)

    p = sub.add_parser("start-load", help="start every scheduler's load and record T0 (needs "
                                          "stage injected, and scheduler nodes)")
    _scenario_args(p)
    # The test harness's override of the aging minimum (v0.3 capture W2,
    # item 10): passed only by the harness scripts, never shown in help.
    p.add_argument("--test-aging-minimum", metavar="<duration>", help=argparse.SUPPRESS)
    p.set_defaults(func=_cmd_start_load)

    p = sub.add_parser("fill", help="a fake game's past run in minutes: every scheduler node "
                                    "on one virtual clock from the virtual T0 to the anchor, "
                                    "the state faults planted at their virtual instants (needs "
                                    "stage injected and the restart record)")
    _scenario_args(p)
    p.set_defaults(func=_cmd_fill)

    p = sub.add_parser("clean-restart", help="a fake game's maintenance restart after the fill: "
                                             "the WAL padded, the statistics reset, the logs "
                                             "removed, the data files dated, every service "
                                             "restarted at one instant, the anchor (needs the "
                                             "fill ok)")
    _scenario_args(p)
    p.set_defaults(func=_cmd_clean_restart)

    p = sub.add_parser("history", help="a fake game's Prometheus past from the virtual T0 to "
                                       "the restart, forged, imported and joined to the tail, "
                                       "then the seam checked (its timer runs it 12 minutes "
                                       "into the tail; needs stage load-started); exit 0 "
                                       "imported with the seam ok, 1 otherwise")
    _scenario_args(p)
    p.add_argument("--check-seam", action="store_true",
                   help="the seam check alone, on a game whose import is recorded ok; records "
                        "nothing; exit 0 ok, 1 failed")
    p.set_defaults(func=_cmd_history)

    p = sub.add_parser("validate", help="the official run of every node's public validator; "
                                        "exit 0 green, 1 red, 2 error")
    _scenario_args(p)
    p.set_defaults(func=_cmd_validate)

    p = sub.add_parser("check", help="run every sealed check, one line per fault instance, "
                                     "then each change's checks and downtime; exit 0 all "
                                     "fixed or passed, 1 any present, failed or over, 3 any "
                                     "too soon, 2 any error or unknown. --early-check, "
                                     "--handover-check: the "
                                     "aging's checks, recorded; exit 0 passed, 1 failed, "
                                     "3 failed only on too-soon readings, 2 refused")
    _scenario_args(p)
    which = p.add_mutually_exclusive_group()
    which.add_argument("--early-check", action="store_true",
                       help="the early check (the host timer runs it; stage load-started)")
    which.add_argument("--handover-check", action="store_true",
                       help="the hand-over check, before status --set handed-over (stage "
                            "load-started; injected with no scheduler node)")
    p.add_argument("--since", metavar="<UTC instant>",
                   help="raise the judged moment (CHECK_SINCE) of the checks judging runs or "
                        "triggers to this time, YYYY-MM-DDTHH:MM:SSZ, a fix the players' "
                        "report dates outside the runner (master spec 12.1)")
    p.add_argument("--instance", action="append", default=[], metavar="<id>",
                   help="run this fault instance's check only (repeatable)")
    p.add_argument("--change", action="append", default=[], metavar="<id>",
                   help="run this change's checks and downtime only (repeatable); with "
                        "--instance, both selections")
    p.set_defaults(func=_cmd_check)

    p = sub.add_parser("snapshot", help="take the hand-over snapshot: every volume copied by its "
                                        "brick's method, on its own host (needs load-started "
                                        "and the earliest hand-over reached; injected with no "
                                        "scheduler node)")
    _scenario_args(p)
    p.set_defaults(func=_cmd_snapshot)

    p = sub.add_parser("restart", help="rebuild a handed-over game under a new game id, from the "
                                       "hand-over snapshot or with no history, every secret "
                                       "kept; refused without --confirmation")
    _scenario_args(p)
    # Not argparse-required: restart refuses a missing or blank one itself (exit 1).
    p.add_argument("--confirmation", metavar="<the player's words>",
                   help="the player's confirmation, in their own words, recorded with the restart")
    p.add_argument("--timeout", type=int, default=300, metavar="SECONDS",
                   help="how long to wait for health checks (default 300)")
    _overlay_range_arg(p, "restart")
    p.set_defaults(func=_cmd_restart)

    from .state import GM_STAGES
    p = sub.add_parser("status", help="the game's recorded state; --set records a stage "
                                      "only the GM can tell")
    _scenario_args(p)
    # Not argparse choices: any other stage is a refused transition (exit 1).
    p.add_argument("--set", metavar="<stage>",
                   help=f"record {', '.join(GM_STAGES)} (each follows the one before; "
                        "handed-over follows load-started, or injected with no scheduler "
                        "node, once the hand-over check passed and the snapshot taken or "
                        "recorded as not fitting)")
    p.set_defaults(func=_cmd_status)

    p = sub.add_parser("exec", help="stream stdin into sh -s in a node's container, as a "
                                    "given user; exits with the script's status (125: "
                                    "the script could not be started)")
    _scenario_args(p)
    p.add_argument("--node", required=True, metavar="<node>", help="node name (db, bastion)")
    p.add_argument("--user", required=True, metavar="<user>",
                   help="user to run as (root, postgres, player)")
    p.add_argument("--env", action="append", default=[], metavar="KEY=VALUE",
                   help="environment variable for the script (repeatable)")
    p.set_defaults(func=_cmd_exec)

    p = sub.add_parser("logs", help="a node's service logs")
    _scenario_args(p)
    p.add_argument("--node", required=True, metavar="<node>", help="node name (db, bastion)")
    p.add_argument("--tail", type=int, metavar="N", help="only the last N lines")
    p.add_argument("--follow", action="store_true", help="keep following the logs")
    p.set_defaults(func=_cmd_logs)

    p = sub.add_parser("provider", help="Fogbank Cloud's provider: the loop that runs a game's "
                                        "servers (its unit's command), its status, and the "
                                        "GM's own changes")
    actions = p.add_subparsers(dest="action", metavar="<action>")
    actions.required = True
    a = actions.add_parser("run", help="the loop, every 5 seconds, until stopped or the game is "
                                       "torn down (the unit dbagm-<game>_provider runs it)")
    _scenario_args(a)
    a = actions.add_parser("status", help="the loop, each server's type, status, queue and "
                                          "drift, the GM-side requests waiting, the bill")
    _scenario_args(a)
    a = actions.add_parser("apply", help="resize a server from the GM side (planting, tests): "
                                         "a request the running loop claims; exit 0 done, "
                                         "1 refused, failed or no outcome")
    _scenario_args(a)
    a.add_argument("server", metavar="<server>")
    a.add_argument("type", metavar="<type>", help="a type of the ladder (mem.l)")
    a.add_argument("--timeout", type=int, default=600, metavar="SECONDS",
                   help="how long to wait for the outcome (default 600)")
    a = actions.add_parser("params", help="set a managed-db server's parameter set from a "
                                          "file of settings to values, from the GM side; exit "
                                          "0 done, 1 refused, failed or no outcome")
    _scenario_args(a)
    a.add_argument("server", metavar="<server>")
    a.add_argument("file", metavar="<file>", help="a YAML mapping, setting to value")
    a.add_argument("--timeout", type=int, default=600, metavar="SECONDS",
                   help="how long to wait for the outcome (default 600)")
    a = actions.add_parser("stop", help="stop the game's provider unit (teardown removes it)")
    _scenario_args(a)
    p.set_defaults(func=_cmd_provider)

    p = sub.add_parser("panel", help="the control panel's loop: the presses, the actions and "
                                     "the scheduled deliveries (its unit's command), its "
                                     "status; the GM never presses")
    actions = p.add_subparsers(dest="action", metavar="<action>")
    actions.required = True
    a = actions.add_parser("run", help="the loop, every 5 seconds, until stopped or the game is "
                                       "torn down (the unit dbagm-<game>_panel runs it)")
    _scenario_args(a)
    a = actions.add_parser("status", help="the loop, the state, the busy teams, the running "
                                          "presses and the last ones (the GM's view)")
    _scenario_args(a)
    a = actions.add_parser("stop", help="stop the game's panel unit (teardown removes it)")
    _scenario_args(a)
    p.set_defaults(func=_cmd_panel)

    p = sub.add_parser("teardown", help="remove everything carrying the game's label, "
                                        "volumes included (never images or the swarm)")
    _scenario_args(p)
    p.add_argument("--reason", metavar="TEXT",
                   help="why the game was stopped, recorded with the teardown (one line)")
    p.set_defaults(func=_cmd_teardown)
    return parser


def main(argv=None):
    from .model import GmError, IncompleteScenario
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except IncompleteScenario as exc:
        print(exc.report())
        print(f"gmctl {args.command}: refused: the scenario is incomplete "
              f"({len(exc.missing)} missing item(s))", file=sys.stderr)
        return 1
    except GmError as exc:
        print(f"gmctl {args.command}: {exc}", file=sys.stderr)
        return 1
