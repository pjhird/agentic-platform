# Lambda container image for the API. Build context is the repo root (see infra/api_stack.py).
FROM public.ecr.aws/lambda/python:3.13
COPY agents ${LAMBDA_TASK_ROOT}/src/agents
COPY apps/api ${LAMBDA_TASK_ROOT}/src/api
RUN pip install --no-cache-dir ${LAMBDA_TASK_ROOT}/src/agents ${LAMBDA_TASK_ROOT}/src/api \
      --target ${LAMBDA_TASK_ROOT} \
 && rm -rf ${LAMBDA_TASK_ROOT}/src
CMD ["agentic_api.main.handler"]
