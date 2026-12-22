# Tasks: Stronger test pipeline and TDD gates

## S1 [refactor] - Move running tests and replacing code into proof.py

- [x] US7/AC1: `tests/test_slice.py::test_red_refuses_a_test_that_already_passes`
- [x] US7/AC2: `tests/test_slice.py::test_green_refuses_changed_tests`
- [x] US7/AC3: `tests/test_verify.py::test_test_that_passes_on_the_old_code`
- [x] US7/AC4: `tests/test_verify.py::test_finished_change_passes`
- [x] US1/AC20: `tests/test_slice.py::test_red_accepts_a_test_that_cannot_be_loaded_but_says_so`
- [x] US3/AC6: `tests/test_slice.py::test_done_runs_the_whole_suite`

## S2 - Every new test must notice a break of the new code

- [x] US1/AC1: `tests/test_breaks.py::test_done_asks_for_a_break`
- [x] US1/AC2: `tests/test_breaks.py::test_done_names_the_test_that_noticed_nothing`
- [x] US1/AC3: `tests/test_breaks.py::test_noticed_break_is_written_and_the_code_restored`
- [x] US1/AC3: `tests/test_breaks.py::test_break_in_a_new_file_that_git_does_not_know`
- [x] US1/AC3: `tests/test_breaks.py::test_text_inside_a_break_is_not_read_as_a_question`
- [x] US1/AC4: `tests/test_breaks.py::test_test_without_assertion_is_exposed`
- [x] US1/AC5: `tests/test_breaks.py::test_break_that_stops_loading_is_refused`
- [x] US1/AC6: `tests/test_breaks.py::test_break_of_an_unchanged_line_is_refused`
- [x] US1/AC7: `tests/test_breaks.py::test_deleted_check_is_put_back_next_to_the_deletion`
- [x] US1/AC8: `tests/test_breaks.py::test_break_belongs_after_green`
- [x] US1/AC16: `tests/test_breaks.py::test_weakened_test_no_longer_notices_its_break`
- [x] US1/AC17: `tests/test_breaks.py::test_deleted_file_is_brought_back`

## S3 - Breaks stay valid across slices

- [x] US1/AC9: `tests/test_breaks_later.py::test_done_refuses_an_outdated_break_of_an_earlier_slice`
- [x] US1/AC10: `tests/test_breaks_later.py::test_break_of_an_earlier_slice_is_recorded_again`
- [x] US1/AC16: `tests/test_breaks_later.py::test_weakened_test_of_an_earlier_slice_is_noticed`
- [x] US1/AC15: `tests/test_breaks_later.py::test_break_is_repaired_when_all_slices_are_done`
- [x] US1/AC18: `tests/test_breaks_later.py::test_done_says_what_it_replayed`

## S4 - verify replays every break

- [x] US1/AC11: `tests/test_breaks_verify.py::test_missing_break_fails`
- [x] US1/AC12: `tests/test_breaks_verify.py::test_break_that_nobody_notices_fails`
- [x] US1/AC13: `tests/test_breaks_verify.py::test_break_of_an_unchanged_line_fails`
- [x] US1/AC14: `tests/test_breaks_verify.py::test_break_that_no_longer_applies_fails`
- [x] US1/AC19: `tests/test_text_breaks.py::test_build_and_review_describe_breaks`

## S6 - Everything that is left

The former slices S6 to S12, in one slice so that the full suite runs once at the end. S5 is left out.
(decided by the developer)

### Nearby tests at done

- [x] US9/AC1: `tests/test_nearby.py::test_done_runs_nearby_tests_only`
- [x] US9/AC1: `tests/test_nearby.py::test_nearby_command_receives_the_changed_files`
- [x] US9/AC2: `tests/test_nearby_kept.py::test_done_refuses_a_broken_nearby_test`
- [x] US9/AC3: `tests/test_nearby_kept.py::test_verify_finds_a_broken_distant_test`
- [x] US9/AC8: `tests/test_nearby.py::test_no_nearby_tests_is_noted`
- [x] US9/AC9: `tests/test_nearby.py::test_missing_nearby_report_is_refused`
- [x] US9/AC10: `tests/test_text_untested.py::test_grill_protects_untested_behaviour`

### Tests that disappear or are skipped

- [x] US2/AC1: `tests/test_missing_tests.py::test_deleted_test_fails`
- [x] US2/AC1: `tests/test_missing_tests.py::test_deleted_test_outside_the_full_run_is_reported_alone`
- [x] US2/AC2: `tests/test_missing_tests.py::test_newly_skipped_test_fails`
- [x] US2/AC3: `tests/test_missing_tests.py::test_deleted_failing_test_fails`
- [x] US2/AC4: `tests/test_missing_tests.py::test_renamed_test_is_reported_by_its_old_name`
- [x] US2/AC5: `tests/test_missing_tests.py::test_listed_removal_passes_and_shows_its_reason`
- [x] US2/AC5: `tests/test_missing_tests.py::test_entry_does_not_excuse_a_twin_in_another_file`
- [x] US2/AC6: `tests/test_missing_tests.py::test_removal_without_reason_blocks_approval`
- [x] US2/AC7: `tests/test_missing_tests_kept.py::test_test_skipped_before_is_not_reported`
- [x] US2/AC8: `tests/test_missing_tests_kept.py::test_test_added_to_the_target_later_is_not_reported`
- [x] US2/AC9: `tests/test_missing_tests.py::test_branch_without_spec_follows_missing_spec`
- [x] US2/AC10: `tests/test_missing_tests.py::test_switched_off_comparison_is_announced`
- [x] US2/AC11: `tests/test_missing_tests.py::test_listed_skip_passes_and_shows_its_reason`
- [x] US2/AC12: `tests/test_missing_tests.py::test_entry_covers_all_cases_or_one`
- [x] US2/AC13: `tests/test_missing_tests.py::test_broken_comparison_fails`
- [x] US2/AC13: `tests/test_missing_tests.py::test_file_broken_on_the_merge_base_does_not_hide_the_others`
- [x] US2/AC14: `tests/test_missing_tests.py::test_only_changed_test_files_run_on_the_merge_base`
- [x] US2/AC15: `tests/test_missing_tests.py::test_helper_without_tests_is_only_named`

### Optional checks per spec

- [x] US3/AC1: `tests/test_choices.py::test_coverage_without_a_command_cannot_be_chosen`
- [x] US3/AC2: `tests/test_choices_kept.py::test_checklist_and_flaky_need_no_setting`
- [x] US3/AC3: `tests/test_choices.py::test_unknown_check_is_refused_with_the_known_ones`
- [x] US3/AC4: `tests/test_choices_kept.py::test_changed_choice_closes_the_code_again`
- [x] US3/AC7: `tests/test_text_choices.py::test_grill_asks_for_the_optional_checks_in_round_one`

### Edge-case checklist

- [x] US4/AC1: `tests/test_checklist.py::test_missing_dimension_blocks_approval`
- [x] US4/AC2: `tests/test_checklist.py::test_unknown_scenario_blocks_approval`
- [x] US4/AC3: `tests/test_checklist.py::test_does_not_apply_needs_a_reason`
- [x] US4/AC4: `tests/test_checklist_kept.py::test_complete_checklist_allows_approval`

### Coverage of the changed lines

- [x] US5/AC1: `tests/test_coverage.py::test_reports_covered_changed_lines`
- [x] US5/AC2: `tests/test_coverage.py::test_floor_fails`
- [x] US5/AC3: `tests/test_coverage.py::test_blank_lines_and_comments_do_not_count`
- [x] US5/AC4: `tests/test_coverage.py::test_unchanged_files_do_not_count`
- [x] US5/AC5: `tests/test_coverage.py::test_code_file_missing_from_the_report_is_uncovered`
- [x] US5/AC6: `tests/test_coverage.py::test_missing_report_fails`
- [x] US5/AC7: `tests/test_coverage.py::test_other_kinds_of_files_are_only_named`
- [x] US5/AC8: `tests/test_coverage.py::test_nothing_to_measure_passes`
- [x] US5/AC9: `tests/test_coverage.py::test_floor_comes_from_the_target_branch`
- [x] US5/AC10: `tests/test_coverage.py::test_done_leaves_coverage_to_review`
- [x] US3/AC5: `tests/test_coverage.py::test_coverage_is_skipped_without_a_command_on_the_target`

### Flaky reruns

- [x] US6/AC1: `tests/test_flaky.py::test_mixed_results_are_reported`
- [x] US6/AC2: `tests/test_flaky.py::test_number_of_reruns_comes_from_the_settings`
- [x] US6/AC3: `tests/test_flaky.py::test_more_flaky_tests_than_allowed_block_done`
- [x] US6/AC4: `tests/test_flaky_kept.py::test_verify_does_not_rerun`
- [x] US3/AC6: `tests/test_flaky_kept.py::test_done_runs_no_check_that_was_not_chosen`

### Setup asks for the new settings

- [x] US8/AC1: `tests/test_text_setup.py::test_setup_asks_for_the_new_settings`
