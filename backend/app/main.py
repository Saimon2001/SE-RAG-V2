import logging
from fastapi import FastAPI
from contextlib import asynccontextmanager
import weaviate
from weaviate.classes.init import AdditionalConfig, Timeout

# Configure logging
logging.basicConfig(
    level=logging.INFO,  # Change to logging.DEBUG for more verbose output
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger(__name__)

#Define the lifespan context manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    config = AdditionalConfig(
        timeout=Timeout(init=30, query=300, insert=120)
    )
    client = weaviate.connect_to_custom(
        http_host="localhost",
        http_port=8082,
        http_secure=False,
        grpc_host="localhost",
        grpc_port=50051,
        grpc_secure=False,
        additional_config=config
    )
    docs = client.collections.get("ProjectSE")
    app.state.weaviate_client = client
    app.state.docs = docs
    logger.info("Weaviate client connected successfully to localhost:8082")
    yield  #Control goes to the app here
    #Teardown phase
    client.close()
    logger.info("Weaviate client closed")

#Initialize the app with lifespan
app = FastAPI(lifespan=lifespan)
app.title = "Vector Database for Microsoft Project"

#routers
from app.api.query import router as query_router
app.include_router(query_router, prefix="/api")

logger.info("FastAPI application initialized - Vector Database for Microsoft Project")