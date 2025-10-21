"""Summarization agent using OpenAI."""
from datetime import datetime
from openai import OpenAI
from utils.logger import get_logger
import json

logger = get_logger('summarizer_agent')

class SummarizerAgent:
    """Agent to summarize notes using OpenAI."""
    
    def __init__(self, api_key):
        """
        Initialize summarizer agent.
        
        Args:
            api_key: OpenAI API key
        """
        self.client = OpenAI(api_key=api_key)
        logger.info("OpenAI client initialized")
    
    def summarize_notes(self, raw_notes):
        """
        Summarize and extract structured information from raw notes.
        
        Args:
            raw_notes: List of note dictionaries from various sources
        
        Returns:
            List of structured summaries:
            [{date, source, summary, action_items, owner, priority, link}]
        """
        if not raw_notes:
            logger.info("No notes to summarize")
            return []
        
        logger.info(f"Summarizing {len(raw_notes)} notes...")
        
        # Group notes by source for better context
        grouped_notes = self._group_notes_by_source(raw_notes)
        
        all_summaries = []
        
        for source, notes in grouped_notes.items():
            try:
                summaries = self._summarize_source_notes(source, notes)
                all_summaries.extend(summaries)
                logger.info(f"Generated {len(summaries)} summaries from {source}")
            except Exception as e:
                logger.error(f"Failed to summarize {source} notes: {str(e)}")
                # Continue with other sources
        
        logger.info(f"Total summaries generated: {len(all_summaries)}")
        return all_summaries
    
    def _group_notes_by_source(self, notes):
        """Group notes by their source."""
        grouped = {}
        for note in notes:
            source = note.get('source', 'unknown')
            if source not in grouped:
                grouped[source] = []
            grouped[source].append(note)
        return grouped
    
    def _summarize_source_notes(self, source, notes):
        """Summarize notes from a single source."""
        # Prepare context for OpenAI
        context = self._build_context(source, notes)
        
        # Call OpenAI API
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system",
                        "content": """You are a PM assistant that extracts structured information from team communications.
                        
For each distinct topic, decision, or action item, create a summary with:
1. A concise summary (1-2 sentences)
2. Action items (comma-separated, or "None")
3. Owner (person responsible, or "Unassigned")
4. Priority (High/Medium/Low based on urgency indicators)

Return your response as a JSON array of objects with keys: summary, action_items, owner, priority.
Focus on work-relevant content. Combine related messages. Skip casual chat."""
                    },
                    {
                        "role": "user",
                        "content": context
                    }
                ],
                temperature=0.3,
                max_tokens=1500
            )
            
            # Parse response
            content = response.choices[0].message.content.strip()
            
            # Try to extract JSON from response
            summaries_data = self._extract_json(content)
            
            # Build structured output
            summaries = []
            for idx, item in enumerate(summaries_data):
                # Get link from original note (use first note's link as fallback)
                link = notes[min(idx, len(notes)-1)].get('link', '')
                
                summaries.append({
                    'date': datetime.now().strftime('%Y-%m-%d %H:%M'),
                    'source': source.replace('_', ' ').title(),
                    'summary': item.get('summary', ''),
                    'action_items': item.get('action_items', 'None'),
                    'owner': item.get('owner', 'Unassigned'),
                    'priority': item.get('priority', 'Medium'),
                    'link': link
                })
            
            return summaries
            
        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}")
            # Return basic summaries as fallback
            return self._create_fallback_summaries(source, notes)
    
    def _build_context(self, source, notes):
        """Build context string from notes."""
        context_parts = [f"Source: {source}\n"]
        
        for i, note in enumerate(notes[:20]):  # Limit to 20 notes to avoid token limits
            if source == 'slack':
                context_parts.append(
                    f"\n[{note.get('channel_name', 'channel')}] "
                    f"{note.get('author', 'Unknown')}: {note.get('text', '')}"
                )
            elif source == 'google_docs':
                context_parts.append(
                    f"\n[Doc: {note.get('doc_title', 'Untitled')}]\n"
                    f"{note.get('content', '')[:500]}"  # Limit content length
                )
            elif source == 'gmail':
                context_parts.append(
                    f"\n[Email from {note.get('from', 'Unknown')}] "
                    f"Subject: {note.get('subject', '')}\n"
                    f"{note.get('body', '')[:300]}"
                )
        
        return ''.join(context_parts)
    
    def _extract_json(self, content):
        """Extract JSON array from OpenAI response."""
        try:
            # Try direct JSON parse
            return json.loads(content)
        except json.JSONDecodeError:
            # Try to find JSON array in text
            start = content.find('[')
            end = content.rfind(']') + 1
            if start != -1 and end != 0:
                try:
                    return json.loads(content[start:end])
                except json.JSONDecodeError:
                    pass
            
            # If all fails, return empty array
            logger.warning("Failed to parse JSON from OpenAI response")
            return []
    
    def _create_fallback_summaries(self, source, notes):
        """Create basic summaries if AI summarization fails."""
        summaries = []
        for note in notes[:5]:  # Limit fallback summaries
            text = ''
            if source == 'slack':
                text = f"{note.get('author', 'Unknown')}: {note.get('text', '')[:200]}"
            elif source == 'google_docs':
                text = f"Doc update: {note.get('doc_title', 'Untitled')}"
            elif source == 'gmail':
                text = f"Email: {note.get('subject', 'No subject')}"
            
            summaries.append({
                'date': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'source': source.replace('_', ' ').title(),
                'summary': text,
                'action_items': 'None',
                'owner': 'Unassigned',
                'priority': 'Medium',
                'link': note.get('link', '')
            })
        
        return summaries

