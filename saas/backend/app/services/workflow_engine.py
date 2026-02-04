from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import UUID
import asyncio
import httpx
import json

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.workflow import (
    Workflow, WorkflowRun, WorkflowStep, WorkflowStepExecution,
    WorkflowRunStatus, StepType
)
from app.services.ai import ai_service


class WorkflowEngine:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.context: Dict[str, Any] = {}
        self.tokens_used = 0
        self.api_calls = 0
    
    async def execute_workflow(
        self,
        workflow: Workflow,
        input_data: Optional[Dict[str, Any]] = None,
        triggered_by: Optional[UUID] = None
    ) -> WorkflowRun:
        """Execute a workflow and return the run result"""
        
        # Create workflow run
        run = WorkflowRun(
            workflow_id=workflow.id,
            triggered_by=triggered_by,
            status=WorkflowRunStatus.RUNNING,
            trigger_type=workflow.trigger_type,
            input_data=input_data,
            started_at=datetime.utcnow(),
        )
        self.db.add(run)
        await self.db.commit()
        await self.db.refresh(run)
        
        # Initialize context with input data and workflow variables
        self.context = {
            "input": input_data or {},
            "variables": workflow.variables or {},
            "steps": {},
        }
        
        try:
            # Get steps ordered by index
            result = await self.db.execute(
                select(WorkflowStep)
                .where(WorkflowStep.workflow_id == workflow.id)
                .order_by(WorkflowStep.order_index)
            )
            steps = result.scalars().all()
            
            # Execute each step
            for step in steps:
                step_result = await self._execute_step(run.id, step)
                self.context["steps"][step.name] = step_result
                
                # Check if step failed and should stop
                if step_result.get("error") and not step.continue_on_error:
                    raise Exception(f"Step '{step.name}' failed: {step_result['error']}")
            
            # Mark run as completed
            run.status = WorkflowRunStatus.COMPLETED
            run.output_data = self.context["steps"]
            
        except Exception as e:
            run.status = WorkflowRunStatus.FAILED
            run.error_message = str(e)
        
        finally:
            run.completed_at = datetime.utcnow()
            run.duration_ms = int((run.completed_at - run.started_at).total_seconds() * 1000)
            run.tokens_used = self.tokens_used
            run.api_calls_made = self.api_calls
            run.estimated_cost = self._calculate_cost()
            
            # Update workflow stats
            workflow.run_count += 1
            if run.status == WorkflowRunStatus.COMPLETED:
                workflow.success_count += 1
            else:
                workflow.failure_count += 1
            workflow.last_run_at = datetime.utcnow()
            
            await self.db.commit()
        
        return run
    
    async def _execute_step(
        self,
        run_id: UUID,
        step: WorkflowStep
    ) -> Dict[str, Any]:
        """Execute a single workflow step"""
        
        # Create step execution record
        execution = WorkflowStepExecution(
            run_id=run_id,
            step_id=step.id,
            status=WorkflowRunStatus.RUNNING,
            started_at=datetime.utcnow(),
        )
        self.db.add(execution)
        await self.db.commit()
        
        try:
            # Resolve input mapping
            input_data = self._resolve_mapping(step.input_mapping, step.config or {})
            execution.input_data = input_data
            
            # Execute based on step type
            result = await self._run_step_action(step.step_type, input_data)
            
            # Apply output mapping
            if step.output_mapping:
                result = self._apply_output_mapping(result, step.output_mapping)
            
            execution.status = WorkflowRunStatus.COMPLETED
            execution.output_data = result
            
        except Exception as e:
            execution.status = WorkflowRunStatus.FAILED
            execution.error_message = str(e)
            result = {"error": str(e)}
        
        finally:
            execution.completed_at = datetime.utcnow()
            execution.duration_ms = int((execution.completed_at - execution.started_at).total_seconds() * 1000)
            await self.db.commit()
        
        return result
    
    async def _run_step_action(
        self,
        step_type: StepType,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run the actual step action"""
        
        # AI Steps
        if step_type == StepType.AI_TEXT_GENERATION:
            result = await ai_service.generate_text(
                prompt=config.get("prompt", ""),
                system_prompt=config.get("system_prompt"),
                max_tokens=config.get("max_tokens", 1000),
                temperature=config.get("temperature", 0.7),
            )
            self.tokens_used += result.get("tokens_used", 0)
            self.api_calls += 1
            return result
        
        elif step_type == StepType.AI_SUMMARIZATION:
            result = await ai_service.summarize(
                text=config.get("text", ""),
                max_length=config.get("max_length", 200),
                style=config.get("style", "concise"),
            )
            self.tokens_used += result.get("tokens_used", 0)
            self.api_calls += 1
            return result
        
        elif step_type == StepType.AI_CLASSIFICATION:
            result = await ai_service.classify(
                text=config.get("text", ""),
                categories=config.get("categories", []),
                allow_multiple=config.get("allow_multiple", False),
            )
            self.tokens_used += result.get("tokens_used", 0)
            self.api_calls += 1
            return result
        
        elif step_type == StepType.AI_EXTRACTION:
            result = await ai_service.extract_entities(
                text=config.get("text", ""),
                entity_types=config.get("entity_types", []),
            )
            self.tokens_used += result.get("tokens_used", 0)
            self.api_calls += 1
            return result
        
        elif step_type == StepType.AI_TRANSLATION:
            result = await ai_service.translate(
                text=config.get("text", ""),
                target_language=config.get("target_language", "English"),
                source_language=config.get("source_language"),
            )
            self.tokens_used += result.get("tokens_used", 0)
            self.api_calls += 1
            return result
        
        elif step_type == StepType.AI_SENTIMENT:
            result = await ai_service.analyze_sentiment(
                text=config.get("text", ""),
                granularity=config.get("granularity", "document"),
            )
            self.tokens_used += result.get("tokens_used", 0)
            self.api_calls += 1
            return result
        
        # Data Steps
        elif step_type == StepType.HTTP_REQUEST:
            return await self._http_request(config)
        
        elif step_type == StepType.DATA_TRANSFORM:
            return self._transform_data(config)
        
        elif step_type == StepType.DATA_FILTER:
            return self._filter_data(config)
        
        # Control Flow
        elif step_type == StepType.CONDITION:
            return self._evaluate_condition(config)
        
        elif step_type == StepType.DELAY:
            delay_seconds = config.get("seconds", 1)
            await asyncio.sleep(delay_seconds)
            return {"delayed": delay_seconds}
        
        # Integration steps
        elif step_type == StepType.EMAIL_SEND:
            return await self._send_email(config)
        
        elif step_type == StepType.SLACK_MESSAGE:
            return await self._send_slack_message(config)
        
        else:
            return {"warning": f"Step type {step_type} not fully implemented"}
    
    async def _http_request(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Make HTTP request"""
        self.api_calls += 1
        
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.request(
                method=config.get("method", "GET"),
                url=config.get("url"),
                headers=config.get("headers", {}),
                json=config.get("body") if config.get("method") in ["POST", "PUT", "PATCH"] else None,
                params=config.get("params"),
            )
            
            try:
                body = response.json()
            except:
                body = response.text
            
            return {
                "status_code": response.status_code,
                "body": body,
                "headers": dict(response.headers),
            }
    
    def _transform_data(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Transform data using jmespath-like expressions"""
        data = config.get("data", {})
        transformations = config.get("transformations", {})
        
        result = {}
        for key, expression in transformations.items():
            # Simple expression evaluation (in production use jmespath)
            if expression.startswith("$."):
                path = expression[2:].split(".")
                value = data
                for p in path:
                    if isinstance(value, dict):
                        value = value.get(p)
                    else:
                        value = None
                        break
                result[key] = value
            else:
                result[key] = expression
        
        return {"transformed": result}
    
    def _filter_data(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Filter data based on conditions"""
        data = config.get("data", [])
        conditions = config.get("conditions", {})
        
        if not isinstance(data, list):
            return {"filtered": data}
        
        filtered = []
        for item in data:
            match = True
            for key, expected in conditions.items():
                if item.get(key) != expected:
                    match = False
                    break
            if match:
                filtered.append(item)
        
        return {"filtered": filtered}
    
    def _evaluate_condition(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate a condition"""
        condition = config.get("condition", "")
        
        # Simple condition evaluation
        # In production, use a safe expression evaluator
        try:
            # Replace variable references
            for key, value in self.context.get("variables", {}).items():
                condition = condition.replace(f"${{{key}}}", json.dumps(value))
            
            result = eval(condition, {"__builtins__": {}}, {})
            return {"result": bool(result), "condition": condition}
        except Exception as e:
            return {"result": False, "error": str(e)}
    
    async def _send_email(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Send email (placeholder - integrate with SendGrid)"""
        self.api_calls += 1
        return {
            "sent": True,
            "to": config.get("to"),
            "subject": config.get("subject"),
        }
    
    async def _send_slack_message(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Send Slack message (placeholder - integrate with Slack API)"""
        self.api_calls += 1
        return {
            "sent": True,
            "channel": config.get("channel"),
            "message": config.get("message"),
        }
    
    def _resolve_mapping(
        self,
        mapping: Optional[Dict[str, str]],
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Resolve input mapping from context"""
        if not mapping:
            return config
        
        resolved = config.copy()
        
        for key, source in mapping.items():
            if source.startswith("input."):
                path = source[6:].split(".")
                value = self.context.get("input", {})
            elif source.startswith("steps."):
                parts = source[6:].split(".", 1)
                step_name = parts[0]
                path = parts[1].split(".") if len(parts) > 1 else []
                value = self.context.get("steps", {}).get(step_name, {})
            elif source.startswith("variables."):
                path = source[10:].split(".")
                value = self.context.get("variables", {})
            else:
                continue
            
            for p in path:
                if isinstance(value, dict):
                    value = value.get(p)
                else:
                    value = None
                    break
            
            resolved[key] = value
        
        return resolved
    
    def _apply_output_mapping(
        self,
        result: Dict[str, Any],
        mapping: Dict[str, str]
    ) -> Dict[str, Any]:
        """Apply output mapping to result"""
        mapped = {}
        for target, source in mapping.items():
            if source.startswith("$."):
                path = source[2:].split(".")
                value = result
                for p in path:
                    if isinstance(value, dict):
                        value = value.get(p)
                    else:
                        value = None
                        break
                mapped[target] = value
            else:
                mapped[target] = result.get(source)
        
        return mapped if mapped else result
    
    def _calculate_cost(self) -> float:
        """Calculate estimated cost based on usage"""
        # Rough cost estimation
        token_cost = self.tokens_used * 0.00003  # ~$0.03 per 1K tokens
        api_cost = self.api_calls * 0.001  # $0.001 per API call
        return round(token_cost + api_cost, 6)
