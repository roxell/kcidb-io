"""v05_04 module tests"""

from copy import deepcopy
from kcidb_io.schema.v05_04 import Version

# We like our "id" pylint: disable=redefined-builtin


SUMMARY = dict(
    id="arm:summary-1",
    origin="arm",
    build_id="arm:build-1",
    sut_id="altra-01",
    benchmark=dict(
        suite="schbench",
        version="6300b8f",
        name="schbench",
        parameters=[
            dict(name="threads", value="16",
                 description="Number of worker threads."),
        ],
    ),
    metric=dict(id="wakeup-latency-p99", unit="us",
                improvement_direction="lower"),
    machines=[
        dict(
            id="node-1",
            role="dut",
            type="physical",
            cloud=dict(is_cloud=False),
            hardware_profile=dict(
                architecture="aarch64",
                cpu=dict(types=[dict(model="0x41:0xd0c", count=80)],
                         threads=80),
                memory=dict(total_gib=256),
            ),
        ),
    ],
    software_profile=dict(settings=dict(cmdline_hash="0a1b2c")),
    mean=101.5,
    mean_kind="arithmetic",
    sample_count=10,
    plan_ids=["p0"],
)

COMPARISON = dict(
    id="arm:comparison-1",
    origin="arm",
    baseline_id="arm:summary-0",
    target_id="arm:summary-1",
    classification=dict(outcome="no_change"),
    method="confidence interval overlap",
    confidence_level=0.95,
    noise_threshold=0.01,
)


def data(**lists):
    """Return a v5.4 dataset with the given object lists"""
    return dict(**Version.new(), **lists)


def test_empty_upgrade():
    """Test upgrading an empty dataset"""
    assert Version.upgrade(Version.previous.new()) == Version.new()


def test_previous_data_is_valid():
    """Check data without performance records validates as before"""
    old_data = dict(
        version=dict(major=Version.major, minor=Version.minor),
        checkouts=[dict(id="arm:checkout-1", origin="arm")],
        builds=[dict(id="arm:build-1", origin="arm",
                     checkout_id="arm:checkout-1")],
    )
    assert Version.is_valid(old_data)


def test_summary_is_valid():
    """Check a minimal summary validates"""
    assert Version.is_valid(data(performance_summaries=[SUMMARY]))


def test_summary_requires_cmdline_hash():
    """Check a summary without a command-line fingerprint is invalid"""
    summary = deepcopy(SUMMARY)
    summary["software_profile"]["settings"] = dict(cmdline="quiet")
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_settings_take_sysctl_and_boot_script():
    """Check the settings can hold sysctl entries and a boot script"""
    summary = deepcopy(SUMMARY)
    settings = summary["software_profile"]["settings"]
    settings["sysctl"] = ["kernel.sched_autogroup_enabled=0"]
    settings["boot_script"] = "echo 0 > /proc/sys/kernel/numa_balancing"
    assert Version.is_valid(data(performance_summaries=[summary]))
    settings["sysctl"] = [""]
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_settings_take_cpufreq_governor_and_boost():
    """Check the settings can hold the CPU governor and boost state"""
    summary = deepcopy(SUMMARY)
    settings = summary["software_profile"]["settings"]
    settings["cpufreq_governor"] = "performance"
    settings["cpu_boost"] = False
    assert Version.is_valid(data(performance_summaries=[summary]))
    settings["cpu_boost"] = "off"
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_summary_requires_mean_kind_and_count():
    """Check a summary without mean_kind or sample_count is invalid"""
    for field in ("mean", "mean_kind", "sample_count"):
        summary = deepcopy(SUMMARY)
        del summary[field]
        assert not Version.is_valid(data(performance_summaries=[summary]))


def test_benchmark_requires_parameters():
    """Check a benchmark without a parameter list is invalid"""
    summary = deepcopy(SUMMARY)
    del summary["benchmark"]["parameters"]
    assert not Version.is_valid(data(performance_summaries=[summary]))
    summary["benchmark"]["parameters"] = []
    assert Version.is_valid(data(performance_summaries=[summary]))


def test_parameter_requires_description():
    """Check a parameter without a description is invalid"""
    summary = deepcopy(SUMMARY)
    del summary["benchmark"]["parameters"][0]["description"]
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_dut_requires_type_and_hardware():
    """Check a DUT without its type or hardware is invalid"""
    for field in ("type", "hardware_profile"):
        summary = deepcopy(SUMMARY)
        del summary["machines"][0][field]
        assert not Version.is_valid(data(performance_summaries=[summary]))


def test_dut_cloud_is_optional():
    """Check a DUT is valid without saying if it is in a cloud"""
    summary = deepcopy(SUMMARY)
    del summary["machines"][0]["cloud"]
    assert Version.is_valid(data(performance_summaries=[summary]))


def test_machine_takes_roles():
    """Check a machine can list the benchmark roles it played"""
    summary = deepcopy(SUMMARY)
    summary["machines"][0]["roles"] = ["client", "server"]
    assert Version.is_valid(data(performance_summaries=[summary]))
    for roles in ([], ["client", "client"], [""]):
        summary["machines"][0]["roles"] = roles
        assert not Version.is_valid(data(performance_summaries=[summary]))


def test_hardware_takes_numa_count():
    """Check a machine can hold its NUMA node count"""
    summary = deepcopy(SUMMARY)
    summary["machines"][0]["hardware_profile"]["numa_count"] = 1
    assert Version.is_valid(data(performance_summaries=[summary]))
    summary["machines"][0]["hardware_profile"]["numa_count"] = 0
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_hardware_takes_product_name():
    """Check a machine can hold its product name"""
    summary = deepcopy(SUMMARY)
    summary["machines"][0]["hardware_profile"]["product_name"] = "R281-P92"
    assert Version.is_valid(data(performance_summaries=[summary]))
    summary["machines"][0]["hardware_profile"]["product_name"] = ""
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_hardware_takes_firmware_version():
    """Check a machine can hold its firmware version"""
    summary = deepcopy(SUMMARY)
    summary["machines"][0]["hardware_profile"]["firmware_version"] = "1.4"
    assert Version.is_valid(data(performance_summaries=[summary]))
    summary["machines"][0]["hardware_profile"]["firmware_version"] = ""
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_support_machine_needs_only_id_and_role():
    """Check a support machine needs only its ID and role"""
    summary = deepcopy(SUMMARY)
    summary["machines"].append(dict(id="node-2", role="support"))
    assert Version.is_valid(data(performance_summaries=[summary]))


def test_virtual_machine_requires_virtualization():
    """Check a virtual machine without its technology is invalid"""
    summary = deepcopy(SUMMARY)
    summary["machines"][0]["type"] = "virtual"
    assert not Version.is_valid(data(performance_summaries=[summary]))
    summary["machines"][0]["virtualization"] = dict(technology="kvm")
    assert Version.is_valid(data(performance_summaries=[summary]))


def test_support_machine_takes_its_own_kernel():
    """Check a host machine can name its own build and software"""
    summary = deepcopy(SUMMARY)
    summary["machines"][0]["type"] = "virtual"
    summary["machines"][0]["virtualization"] = dict(
        technology="kvm", host_machine_id="host-1")
    summary["machines"].append(dict(
        id="host-1",
        role="support",
        build_id="arm:build-host",
        software_profile=dict(settings=dict(cmdline_hash="3c4d5e")),
    ))
    assert Version.is_valid(data(performance_summaries=[summary]))
    summary["machines"][1]["software_profile"] = dict(settings=dict())
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_dut_does_not_take_a_build():
    """Check a DUT can not name another build than the summary"""
    summary = deepcopy(SUMMARY)
    summary["machines"][0]["build_id"] = "arm:build-2"
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_summary_requires_sut_or_sut_class():
    """Check a summary needs exactly one of sut_id and sut_class"""
    summary = deepcopy(SUMMARY)
    del summary["sut_id"]
    assert not Version.is_valid(data(performance_summaries=[summary]))
    summary["sut_class"] = "aws-m7g.metal"
    summary["machines"][0]["sut_id"] = "aws-m7g.metal-01"
    assert Version.is_valid(data(performance_summaries=[summary]))
    summary["sut_id"] = "aws-m7g.metal-01"
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_pooled_summary_names_member_suts():
    """Check a summary pooled over a SUT class can name its member SUTs"""
    summary = deepcopy(SUMMARY)
    del summary["sut_id"]
    summary["sut_class"] = "aws-m7g.metal"
    summary["machines"][0]["sut_id"] = "aws-m7g.metal-01"
    assert Version.is_valid(data(performance_summaries=[summary]))


def test_pooled_summary_requires_machine_sut():
    """Check a pooled summary with a machine without its SUT is invalid"""
    summary = deepcopy(SUMMARY)
    del summary["sut_id"]
    summary["sut_class"] = "aws-m7g.metal"
    assert not Version.is_valid(data(performance_summaries=[summary]))
    summary["machines"][0]["sut_id"] = "aws-m7g.metal-01"
    assert Version.is_valid(data(performance_summaries=[summary]))


def test_summary_takes_kernel_config():
    """Check a summary can carry the kernel configuration text"""
    summary = deepcopy(SUMMARY)
    summary["kernel_config"] = "CONFIG_ARM64=y\n"
    assert Version.is_valid(data(performance_summaries=[summary]))
    summary["kernel_config"] = ""
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_summary_takes_image():
    """Check a summary can name its container image and digest"""
    summary = deepcopy(SUMMARY)
    summary["image"] = "registry.example.com/schbench:v1.0"
    summary["image_digest"] = "sha256:" + "0" * 64
    assert Version.is_valid(data(performance_summaries=[summary]))
    summary["image_digest"] = "0" * 64
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_summary_requires_plan_ids():
    """Check a summary names the plan executions behind it"""
    summary = deepcopy(SUMMARY)
    summary["plan_ids"] = ["p0", "p1"]
    assert Version.is_valid(data(performance_summaries=[summary]))
    summary["plan_ids"] = ["p0", "p0"]
    assert not Version.is_valid(data(performance_summaries=[summary]))
    summary["plan_ids"] = []
    assert not Version.is_valid(data(performance_summaries=[summary]))
    del summary["plan_ids"]
    assert not Version.is_valid(data(performance_summaries=[summary]))


def test_dedup_merges_summaries():
    """Check summaries sent twice under one ID are merged"""
    deduped = Version.dedup(data(performance_summaries=[SUMMARY, SUMMARY]))
    assert deduped["performance_summaries"] == [SUMMARY]

    other = dict(SUMMARY, id="arm:summary-2")
    deduped = Version.dedup(data(performance_summaries=[SUMMARY, other]))
    assert deduped["performance_summaries"] == [SUMMARY, other]


def test_comparison_is_valid():
    """Check a minimal comparison validates"""
    assert Version.is_valid(data(performance_comparisons=[COMPARISON]))


def test_comparison_requires_outcome():
    """Check a comparison without an outcome is invalid"""
    comparison = deepcopy(COMPARISON)
    comparison["classification"] = dict(reliability="high")
    assert not Version.is_valid(data(performance_comparisons=[comparison]))


def test_classification_takes_reliability():
    """Check a classification can hold a reliability, and not a score"""
    comparison = deepcopy(COMPARISON)
    for reliability in ("high", "medium", "low"):
        comparison["classification"].update(reliability=reliability)
        assert Version.is_valid(data(performance_comparisons=[comparison]))
    comparison["classification"].update(reliability="unknown")
    assert not Version.is_valid(data(performance_comparisons=[comparison]))
    for field in ("priority", "priority_score", "severity"):
        comparison["classification"] = {"outcome": "regression", field: 1}
        assert not Version.is_valid(
            data(performance_comparisons=[comparison]))


def test_comparison_requires_analysis_settings():
    """Check a comparison without its method or settings is invalid"""
    for field in ("method", "confidence_level", "noise_threshold"):
        comparison = deepcopy(COMPARISON)
        del comparison[field]
        assert not Version.is_valid(
            data(performance_comparisons=[comparison]))


def test_dedup_merges_comparisons():
    """Check comparisons sent twice under one ID are merged"""
    deduped = Version.dedup(data(performance_comparisons=[COMPARISON,
                                                          COMPARISON]))
    assert deduped["performance_comparisons"] == [COMPARISON]

    other = dict(COMPARISON, id="arm:comparison-2")
    deduped = Version.dedup(data(performance_comparisons=[COMPARISON,
                                                          other]))
    assert deduped["performance_comparisons"] == [COMPARISON, other]
