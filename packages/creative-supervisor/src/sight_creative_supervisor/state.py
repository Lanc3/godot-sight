from __future__ import annotations

COMMANDS_BY_STATE = {
    "created": ["creative_brief_create"],
    "briefed": ["creative_project_dna"],
    "project_dna_loaded": ["creative_design_space_map"],
    "design_space_mapped": ["creative_assumption_mine"],
    "assumptions_mined": ["creative_precedent_search"],
    "precedents_loaded": ["creative_feature_spec_create"],
    "feature_spec_created": ["creative_concept_generate"],
    "candidates_generated": ["creative_concept_evaluate"],
    "candidates_evaluated": ["creative_frontier_select"],
    "frontier_selected": ["creative_experiment_compile"],
    "experiments_compiled": ["creative_experiment_validate"],
    "implementation_ready": ["creative_experiment_run"],
    "sight_evidence_collected": ["creative_evidence_analyze"],
    "evidence_analyzed": ["creative_mda_analyze"],
    "mda_analyzed": ["creative_reframe_suggest", "creative_decision_record"],
    "reframe_suggested": ["creative_decision_record"],
    "decision_recorded": [],
}

TRANSITIONS = {
    "creative_brief_create": ("created", "briefed"),
    "creative_project_dna": ("briefed", "project_dna_loaded"),
    "creative_design_space_map": ("project_dna_loaded", "design_space_mapped"),
    "creative_assumption_mine": ("design_space_mapped", "assumptions_mined"),
    "creative_precedent_search": ("assumptions_mined", "precedents_loaded"),
    "creative_feature_spec_create": ("precedents_loaded", "feature_spec_created"),
    "creative_concept_generate": ("feature_spec_created", "candidates_generated"),
    "creative_concept_evaluate": ("candidates_generated", "candidates_evaluated"),
    "creative_frontier_select": ("candidates_evaluated", "frontier_selected"),
    "creative_experiment_compile": ("frontier_selected", "experiments_compiled"),
    "creative_experiment_validate": ("experiments_compiled", "implementation_ready"),
    "creative_experiment_run": ("implementation_ready", "sight_evidence_collected"),
    "creative_evidence_analyze": ("sight_evidence_collected", "evidence_analyzed"),
    "creative_mda_analyze": ("evidence_analyzed", "mda_analyzed"),
    "creative_reframe_suggest": ("mda_analyzed", "reframe_suggested"),
    "creative_decision_record": (("mda_analyzed", "reframe_suggested"), "decision_recorded"),
}


def next_allowed_tools(state: str) -> list[str]:
    return COMMANDS_BY_STATE.get(state, [])


def transition_for(tool: str, state: str) -> tuple[str | tuple[str, ...], str]:
    required_state, next_state = TRANSITIONS[tool]
    if isinstance(required_state, tuple):
        return required_state, next_state
    return required_state, next_state


def is_allowed(state: str, tool: str) -> bool:
    return tool in next_allowed_tools(state)
