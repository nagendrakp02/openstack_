"""
MCP Context Server for Multi-Agent Framework

This module provides a server implementation for the Model Context Protocol,
enabling agents to communicate and share state through a centralized context manager.
"""

import asyncio
import json
import logging
import socket
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass
from contextlib import asynccontextmanager
import threading
import time

from .context_manager import ContextManager

logger = logging.getLogger(__name__)


@dataclass
class ContextRequest:
    """Represents a context management request."""
    action: str
    agent_name: str
    data: Dict[str, Any]
    request_id: str


@dataclass
class ContextResponse:
    """Represents a context management response."""
    success: bool
    data: Optional[Dict[str, Any]]
    error: Optional[str]
    request_id: str


class ContextServer:
    """MCP Context Server for multi-agent communication."""
    
    def __init__(self, host: str = "localhost", port: int = 8765, context_file: Optional[str] = None):
        """
        Initialize the context server.
        
        Args:
            host: Host to bind the server to
            port: Port to bind the server to
            context_file: Optional file to persist context
        """
        self.host = host
        self.port = port
        self.context_manager = ContextManager(context_file)
        self._server: Optional[asyncio.Server] = None
        self._running = False
        self._request_handlers: Dict[str, Callable] = {
            "set_session": self._handle_set_session,
            "update_agent_state": self._handle_update_agent_state,
            "get_agent_state": self._handle_get_agent_state,
            "update_shared_state": self._handle_update_shared_state,
            "get_shared_state": self._handle_get_shared_state,
            "add_conversation": self._handle_add_conversation,
            "get_conversation": self._handle_get_conversation,
            "update_resources": self._handle_update_resources,
            "get_resources": self._handle_get_resources,
            "add_error": self._handle_add_error,
            "get_errors": self._handle_get_errors,
            "clear_context": self._handle_clear_context,
            "get_context_summary": self._handle_get_context_summary
        }
    
    async def start(self):
        """Start the context server."""
        if self._running:
            logger.warning("Context server is already running")
            return
        
        try:
            self._server = await asyncio.start_server(
                self._handle_client,
                self.host,
                self.port
            )
            
            addr = self._server.sockets[0].getsockname()
            logger.info(f"Context server started on {addr[0]}:{addr[1]}")
            
            self._running = True
            
            async with self._server:
                await self._server.serve_forever()
                
        except Exception as e:
            logger.error(f"Failed to start context server: {e}")
            raise
    
    def start_background(self):
        """Start the server in a background thread."""
        server_thread = threading.Thread(target=self._run_server, daemon=True)
        server_thread.start()
        
        # Wait for server to start
        max_attempts = 10
        for _ in range(max_attempts):
            if self._is_server_running():
                logger.info("Background context server started successfully")
                return
            time.sleep(0.1)
        
        raise RuntimeError("Failed to start background context server")
    
    def _run_server(self):
        """Run the server in a separate thread."""
        try:
            asyncio.run(self.start())
        except Exception as e:
            logger.error(f"Background server error: {e}")
    
    def _is_server_running(self) -> bool:
        """Check if the server is running by attempting to connect."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.1)
                s.connect((self.host, self.port))
                return True
        except (socket.error, ConnectionRefusedError):
            return False
    
    async def stop(self):
        """Stop the context server."""
        if self._server:
            self._server.close()
            await self._server.wait_closed()
            self._running = False
            logger.info("Context server stopped")
    
    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """Handle a client connection."""
        client_addr = writer.get_extra_info('peername')
        logger.debug(f"New client connection from {client_addr}")
        
        try:
            while True:
                # Read request
                data = await reader.readline()
                if not data:
                    break
                
                try:
                    request_data = json.loads(data.decode())
                    request = ContextRequest(
                        action=request_data["action"],
                        agent_name=request_data["agent_name"],
                        data=request_data.get("data", {}),
                        request_id=request_data.get("request_id", "")
                    )
                    
                    # Handle request
                    response = await self._process_request(request)
                    
                    # Send response
                    response_data = {
                        "success": response.success,
                        "data": response.data,
                        "error": response.error,
                        "request_id": response.request_id
                    }
                    
                    writer.write(json.dumps(response_data).encode() + b'\n')
                    await writer.drain()
                    
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON from {client_addr}: {e}")
                    error_response = ContextResponse(
                        success=False,
                        data=None,
                        error="Invalid JSON format",
                        request_id=""
                    )
                    writer.write(json.dumps(error_response.__dict__).encode() + b'\n')
                    await writer.drain()
                
        except asyncio.CancelledError:
            logger.info(f"Client connection from {client_addr} cancelled")
        except Exception as e:
            logger.error(f"Error handling client {client_addr}: {e}")
        finally:
            writer.close()
            await writer.wait_closed()
            logger.debug(f"Client connection from {client_addr} closed")
    
    async def _process_request(self, request: ContextRequest) -> ContextResponse:
        """Process a context management request."""
        try:
            handler = self._request_handlers.get(request.action)
            if not handler:
                return ContextResponse(
                    success=False,
                    data=None,
                    error=f"Unknown action: {request.action}",
                    request_id=request.request_id
                )
            
            result = await handler(request)
            return ContextResponse(
                success=True,
                data=result,
                error=None,
                request_id=request.request_id
            )
            
        except Exception as e:
            logger.error(f"Error processing request {request.action}: {e}")
            return ContextResponse(
                success=False,
                data=None,
                error=str(e),
                request_id=request.request_id
            )
    
    # Request handlers
    
    async def _handle_set_session(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle set session request."""
        session_id = request.data.get("session_id")
        if not session_id:
            raise ValueError("session_id is required")
        
        await self.context_manager.set_session_id(session_id)
        return {"message": f"Session set to {session_id}"}
    
    async def _handle_update_agent_state(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle update agent state request."""
        state = request.data.get("state", {})
        await self.context_manager.update_agent_state(request.agent_name, state)
        return {"message": f"Agent {request.agent_name} state updated"}
    
    async def _handle_get_agent_state(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle get agent state request."""
        state = await self.context_manager.get_agent_state(request.agent_name)
        return {"agent_name": request.agent_name, "state": state}
    
    async def _handle_update_shared_state(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle update shared state request."""
        key = request.data.get("key")
        value = request.data.get("value")
        if key is None:
            raise ValueError("key is required")
        
        await self.context_manager.update_shared_state(key, value)
        return {"message": f"Shared state {key} updated"}
    
    async def _handle_get_shared_state(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle get shared state request."""
        key = request.data.get("key")
        if key is None:
            raise ValueError("key is required")
        
        value = await self.context_manager.get_shared_state(key)
        return {"key": key, "value": value}
    
    async def _handle_add_conversation(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle add conversation message request."""
        message = request.data.get("message")
        message_type = request.data.get("type", "text")
        
        if not message:
            raise ValueError("message is required")
        
        await self.context_manager.add_conversation_message(
            request.agent_name, message, message_type
        )
        return {"message": "Conversation message added"}
    
    async def _handle_get_conversation(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle get conversation history request."""
        limit = request.data.get("limit")
        history = await self.context_manager.get_conversation_history(limit)
        return {"history": history}
    
    async def _handle_update_resources(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle update resources request."""
        resource_type = request.data.get("resource_type")
        resource_data = request.data.get("resource_data", {})
        
        if not resource_type:
            raise ValueError("resource_type is required")
        
        await self.context_manager.update_resources(resource_type, resource_data)
        return {"message": f"Resources {resource_type} updated"}
    
    async def _handle_get_resources(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle get resources request."""
        resource_type = request.data.get("resource_type")
        resources = await self.context_manager.get_resources(resource_type)
        return {"resources": resources}
    
    async def _handle_add_error(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle add error request."""
        error_message = request.data.get("error_message")
        error_details = request.data.get("error_details")
        
        if not error_message:
            raise ValueError("error_message is required")
        
        await self.context_manager.add_error(
            request.agent_name, error_message, error_details
        )
        return {"message": "Error logged"}
    
    async def _handle_get_errors(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle get errors request."""
        limit = request.data.get("limit")
        errors = await self.context_manager.get_errors(limit)
        return {"errors": errors}
    
    async def _handle_clear_context(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle clear context request."""
        await self.context_manager.clear_context()
        return {"message": "Context cleared"}
    
    async def _handle_get_context_summary(self, request: ContextRequest) -> Dict[str, Any]:
        """Handle get context summary request."""
        summary = self.context_manager.get_context_summary()
        return summary


@asynccontextmanager
async def context_server_context(host: str = "localhost", port: int = 8765, context_file: Optional[str] = None):
    """Context manager for the context server."""
    server = ContextServer(host, port, context_file)
    try:
        await server.start()
        yield server
    finally:
        await server.stop()