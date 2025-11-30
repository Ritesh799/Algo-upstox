from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import RedirectResponse
from contextlib import asynccontextmanager
from typing import Dict

from config.settings import settings
from config.instruments import Instrument
from models.config_models import InstrumentConfig, TradingConfig
from core.engine import TradingEngine
from utils.logger import logger


# Global engine instance
engine = TradingEngine()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI app"""
    # Startup
    await engine.initialize()
    logger.info("Application started")
    yield
    # Shutdown
    await engine.stop_trading()
    logger.info("Application stopped")


app = FastAPI(
    title="Algo Trading System - Upstox",
    description="EMA-based algorithmic trading for Options",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "running",
        "message": "Algo Trading System is operational",
        "version": "1.0.0"
    }


@app.get("/auth/login")
async def login():
    """Redirect to Upstox login page"""
    auth_url = engine.token_manager.get_auth_url()
    return RedirectResponse(url=auth_url)


@app.get("/callback")
async def auth_callback(code: str = Query(...)):
    """Handle Upstox OAuth callback"""
    try:
        token_data = await engine.token_manager.exchange_code_for_token(code)
        return {
            "status": "success",
            "message": "Authentication successful",
            "expires_at": token_data.expires_at
        }
    except Exception as e:
        logger.error(f"Authentication failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/config/instrument")
async def configure_instrument(config: InstrumentConfig):
    """Configure trading parameters for an instrument"""
    try:
        await engine.configure_instrument(config)
        return {
            "status": "success",
            "message": f"Configuration saved for {config.instrument.value}"
        }
    except Exception as e:
        logger.error(f"Configuration failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/config/bulk")
async def configure_bulk(config: TradingConfig):
    """Configure multiple instruments at once"""
    try:
        for instrument, inst_config in config.instruments.items():
            await engine.configure_instrument(inst_config)
        
        return {
            "status": "success",
            "message": f"Configured {len(config.instruments)} instruments"
        }
    except Exception as e:
        logger.error(f"Bulk configuration failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/config/{instrument}")
async def get_config(instrument: Instrument):
    """Get configuration for an instrument"""
    if instrument not in engine.instrument_configs:
        raise HTTPException(status_code=404, detail="Instrument not configured")
    
    config = engine.instrument_configs[instrument]
    return config.dict()


@app.post("/trading/start")
async def start_trading():
    """Start the trading engine"""
    try:
        if engine.running:
            return {"status": "already_running", "message": "Trading already active"}
        
        # Start in background
        import asyncio
        asyncio.create_task(engine.start_trading())
        
        return {
            "status": "success",
            "message": "Trading engine started",
            "instruments": list(engine.instrument_configs.keys())
        }
    except Exception as e:
        logger.error(f"Failed to start trading: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/trading/stop")
async def stop_trading():
    """Stop the trading engine"""
    try:
        await engine.stop_trading()
        return {"status": "success", "message": "Trading engine stopped"}
    except Exception as e:
        logger.error(f"Failed to stop trading: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/trading/status")
async def get_status():
    """Get current trading status"""
    return {
        "running": engine.running,
        "configured_instruments": [
            {
                "instrument": inst.value,
                "enabled": config.enabled,
                "lot_size": config.lot_size,
                "timeframe": config.timeframe,
                "direction": config.trade_direction.value
            }
            for inst, config in engine.instrument_configs.items()
        ]
    }


@app.get("/positions")
async def get_positions():
    """Get current open positions"""
    try:
        positions = await engine.upstox_client.get_positions()
        return {"positions": positions}
    except Exception as e:
        logger.error(f"Failed to fetch positions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/positions/exit-all")
async def exit_all_positions():
    """Exit all open positions"""
    try:
        positions = await engine.upstox_client.get_positions()
        await engine.order_manager.exit_all_positions(positions)
        return {
            "status": "success",
            "message": f"Exited {len(positions)} positions"
        }
    except Exception as e:
        logger.error(f"Failed to exit positions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.ENVIRONMENT == "development"
    )