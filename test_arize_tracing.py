#!/usr/bin/env python3
"""Test script to verify Arize tracing is working correctly."""
import os
from config import Config
from utils.logger import setup_logger, get_logger
from utils.tracing import setup_arize_tracing

# Setup logger
setup_logger()
logger = get_logger('test_arize_tracing')

def test_tracing():
    """Test that Arize tracing is properly configured and working."""
    logger.info("=" * 60)
    logger.info("Testing Arize Tracing Setup")
    logger.info("=" * 60)
    
    # Step 1: Check configuration
    logger.info("\n1. Checking Arize configuration...")
    
    if not Config.ARIZE_SPACE_ID:
        logger.error("   ✗ ARIZE_SPACE_ID is not set in .env file")
        return False
    else:
        logger.info(f"   ✓ ARIZE_SPACE_ID: {Config.ARIZE_SPACE_ID[:8]}...")
    
    if not Config.ARIZE_API_KEY:
        logger.error("   ✗ ARIZE_API_KEY is not set in .env file")
        return False
    else:
        logger.info(f"   ✓ ARIZE_API_KEY: {Config.ARIZE_API_KEY[:8]}...")
    
    logger.info(f"   ✓ ARIZE_PROJECT_NAME: {Config.ARIZE_PROJECT_NAME}")
    
    # Step 2: Initialize tracing
    logger.info("\n2. Initializing Arize tracing...")
    tracer_provider = setup_arize_tracing(
        space_id=Config.ARIZE_SPACE_ID,
        api_key=Config.ARIZE_API_KEY,
        project_name=Config.ARIZE_PROJECT_NAME
    )
    
    if not tracer_provider:
        logger.error("   ✗ Failed to initialize Arize tracing")
        return False
    
    # Step 3: Test OpenAI call
    logger.info("\n3. Testing OpenAI instrumentation...")
    
    if not Config.OPENAI_API_KEY:
        logger.warning("   ⚠ OPENAI_API_KEY is not set - skipping OpenAI test")
        logger.info("   Set OPENAI_API_KEY in .env to test end-to-end tracing")
    else:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=Config.OPENAI_API_KEY)
            
            logger.info("   Sending test request to OpenAI...")
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "user", "content": "Say 'Arize tracing test successful!' in 5 words or less."}
                ],
                max_tokens=20
            )
            
            result = response.choices[0].message.content
            logger.info(f"   ✓ OpenAI Response: {result}")
            logger.info("   ✓ This call should now appear in your Arize dashboard!")
            
        except Exception as e:
            logger.error(f"   ✗ OpenAI test failed: {str(e)}")
            return False
    
    # Step 4: Success
    logger.info("\n" + "=" * 60)
    logger.info("✓ Arize Tracing Setup Complete!")
    logger.info("=" * 60)
    logger.info("\nNext steps:")
    logger.info("1. Go to your Arize dashboard: https://arize.com")
    logger.info(f"2. Select project: {Config.ARIZE_PROJECT_NAME}")
    logger.info("3. Navigate to the Tracing page")
    logger.info("4. You should see the test trace appear within a few seconds")
    logger.info("\nRun your NoteSync agent with: python main.py")
    
    return True

def main():
    """Main entry point."""
    try:
        success = test_tracing()
        if not success:
            logger.error("\n⚠ Tracing test failed. Please check the errors above.")
            logger.error("See ARIZE_SETUP.md for detailed setup instructions.")
    except Exception as e:
        logger.error(f"\nTest error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

