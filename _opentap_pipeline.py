from kfp import dsl, compiler

@dsl.container_component
def run_opentap_plan(plan_path: str):
    return dsl.ContainerSpec(
        image='opentap-runner:v1.0',
        command=['tap', 'run'],
        args=[plan_path, '--non-interactive']
    )

@dsl.pipeline(name='opentap-validation-pipeline')
def opentap_pipeline(plan_path: str = 'plans/MyPlan.TapPlan'):
    run_opentap_plan(plan_path=plan_path)

compiler.Compiler().compile(opentap_pipeline, 'opentap_pipeline.yaml')
