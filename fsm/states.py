from aiogram.fsm.state import State, StatesGroup


class TZWizardStates(StatesGroup):
    step_1_goal = State()
    step_2_audience = State()
    step_3_features = State()
    step_4_constraints = State()
    step_5_outcome = State()
    generating = State()


class ImageGenerationStates(StatesGroup):
    waiting_prompt = State()
    generating = State()


class DeployStates(StatesGroup):
    waiting_type = State()
    waiting_code = State()
    analyzing = State()
