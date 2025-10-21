"""Roadmap-specific summarization agent using OpenAI."""
from datetime import datetime
from openai import OpenAI
from utils.logger import get_logger
import json

logger = get_logger('roadmap_summarizer_agent')

class RoadmapSummarizerAgent:
    """Agent to summarize notes for roadmap tracking (problems, risks, action items, updates)."""
    
    def __init__(self, api_key):
        """
        Initialize roadmap summarizer agent.
        
        Args:
            api_key: OpenAI API key
        """
        self.client = OpenAI(api_key=api_key)
        logger.info("OpenAI client initialized for roadmap mode")
    
    def summarize_by_feature(self, feature_messages):
        """
        Summarize messages grouped by feature.
        
        Args:
            feature_messages: Dict of {feature_name: [messages]}
        
        Returns:
            Dict of {feature_name: summary_text}
        """
        if not feature_messages:
            logger.info("No feature messages to summarize")
            return {}
        
        logger.info(f"Summarizing updates for {len(feature_messages)} features...")
        
        feature_summaries = {}
        
        for feature_name, messages in feature_messages.items():
            if not messages:
                continue
            
            try:
                summary = self._summarize_feature_messages(feature_name, messages)
                if summary:
                    feature_summaries[feature_name] = summary
                    logger.info(f"Generated summary for feature: {feature_name}")
            except Exception as e:
                logger.error(f"Failed to summarize {feature_name}: {str(e)}")
                # Continue with other features
        
        logger.info(f"Total feature summaries generated: {len(feature_summaries)}")
        return feature_summaries
    
    def _summarize_feature_messages(self, feature_name, messages):
        """Summarize messages for a single feature."""
        # Build context from messages
        context = self._build_context(feature_name, messages)
        
        # Call OpenAI API
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system",
                        "content": """You are a PM assistant summarizing feature updates for a roadmap tracker.

For the given feature and its Slack messages, create a CONCISE summary (2-3 sentences max) that highlights ONLY:
1. **Problems** - Any issues, blockers, or challenges mentioned
2. **Risks** - Potential delays, dependencies, or concerns
3. **Action Items** - Specific next steps or tasks that need to be done
4. **Major Updates** - Releases, completions, significant progress, or delays

IMPORTANT:
- Be extremely concise (2-3 sentences total)
- Only mention what's actually discussed in the messages
- Skip casual chat, questions, or minor updates
- If nothing significant, return empty string
- Don't add speculation or context not in the messages
- Use active voice and specific details

Format: Plain text, no bullet points, no markdown."""
                    },
                    {
                        "role": "user",
                        "content": context
                    }
                ],
                temperature=0.3,
                max_tokens=200
            )
            
            # Extract summary
            summary = response.choices[0].message.content.strip()
            
            # If OpenAI returned empty or too generic, skip
            if not summary or len(summary) < 10:
                logger.info(f"No significant updates for {feature_name}")
                return None
            
            return summary
            
        except Exception as e:
            logger.error(f"OpenAI API error for {feature_name}: {str(e)}")
            # Return simple fallback
            return self._create_fallback_summary(messages)
    
    def _build_context(self, feature_name, messages):
        """Build context string from messages."""
        context_parts = [f"Feature: {feature_name}\n"]
        context_parts.append(f"Messages from the last hour:\n")
        
        for msg in messages[:20]:  # Limit to 20 messages
            author = msg.get('author', 'Unknown')
            text = msg.get('text', '')
            timestamp = msg.get('timestamp', '')
            
            context_parts.append(f"\n[{author}]: {text}")
        
        return ''.join(context_parts)
    
    def _create_fallback_summary(self, messages):
        """Create simple fallback if AI fails."""
        if not messages:
            return None
        
        # Just take the first substantial message
        for msg in messages:
            text = msg.get('text', '')
            if len(text) > 20:
                return f"Update: {text[:150]}..."
        
        return None

