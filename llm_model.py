"""
LLM Model Loading and Generation Module
"""
import torch
from typing import List, Dict
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

import config


class LLMModel:
    """Handles LLM model loading and text generation"""
    
    def __init__(self, model_name: str = None, device: str = None, load_in_8bit: bool = True):
        """
        Initialize the LLM model.
        
        Args:
            model_name: Name of the HuggingFace model
            device: Device to use
            load_in_8bit: Whether to use 8-bit quantization
        """
        self.model_name = model_name or config.LLM_MODEL_NAME
        self.device = device or config.get_device()
        self.load_in_8bit = load_in_8bit
        
        print(f"🤖 Loading LLM: {self.model_name}")
        print(f"🖥️  Device: {self.device}")
        print(f"⚙️  8-bit quantization: {self.load_in_8bit}")
        
        # Configure quantization
        if self.load_in_8bit and self.device == 'cuda':
            self.bnb_config = BitsAndBytesConfig(
                load_in_8bit=True, 
                llm_int8_threshold=6.0,
                llm_int8_enable_fp32_cpu_offload=False 
            )
        else:
            self.bnb_config = None
            if self.device == 'cpu':
                print("⚠️  Running on CPU - this will be slow. Consider using a GPU.")
        
        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name,
            trust_remote_code=True
        )
        
        # Load model
        model_kwargs = {
            "trust_remote_code": True,
        }
        
        if self.bnb_config:
            model_kwargs["quantization_config"] = self.bnb_config
            model_kwargs["device_map"] = "auto"
            model_kwargs["torch_dtype"] = torch.float16
        else:
            model_kwargs["torch_dtype"] = torch.float32
        
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            **model_kwargs
        )
        
        # Move to device if not using device_map
        if not self.bnb_config:
            self.model = self.model.to(self.device)
        
        # Set pad token
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
            self.tokenizer.pad_token_id = self.tokenizer.eos_token_id
        
        # Calculate model size
        try:
            model_size = self.model.get_memory_footprint() / 1e9
            print(f"✅ Model loaded! Size: {model_size:.2f} GB")
        except:
            print(f"✅ Model loaded!")
    
    def generate(
        self,
        messages: List[Dict[str, str]],
        max_new_tokens: int = None,
        temperature: float = None,
        top_p: float = None,
        repetition_penalty: float = None,
        do_sample: bool = True
    ) -> str:
        """
        Generate text from messages using the LLM.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            max_new_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            top_p: Nucleus sampling parameter
            repetition_penalty: Repetition penalty
            do_sample: Whether to use sampling
            
        Returns:
            Generated text string
        """
        max_new_tokens = max_new_tokens or config.MAX_NEW_TOKENS
        temperature = temperature or config.TEMPERATURE
        top_p = top_p or config.TOP_P
        repetition_penalty = repetition_penalty or config.REPETITION_PENALTY
        
        # Apply chat template
        prompt = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )
        
        # Tokenize
        inputs = self.tokenizer(
            prompt, 
            return_tensors="pt", 
            truncation=True, 
            max_length=4096
        ).to(self.model.device)
        
        input_length = inputs["input_ids"].shape[1]
        
        # Stop token IDs (model-specific)
        stop_token_ids = [self.tokenizer.eos_token_id, 151645]
        
        # Generate
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                top_p=top_p,    
                do_sample=do_sample,
                repetition_penalty=repetition_penalty, 
                pad_token_id=self.tokenizer.pad_token_id,
                eos_token_id=stop_token_ids
            )
        
        # Decode only the new tokens
        response_tokens = outputs[0][input_length:]
        answer = self.tokenizer.decode(response_tokens, skip_special_tokens=True)
        
        return answer
    
    def generate_short(
        self,
        messages: List[Dict[str, str]],
        max_new_tokens: int = 30,
        temperature: float = 0.1
    ) -> str:
        """
        Generate short text (useful for question rewriting).
        
        Args:
            messages: List of message dictionaries
            max_new_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            Generated text string
        """
        prompt = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )
        
        inputs = self.tokenizer(
            prompt, 
            return_tensors="pt", 
            truncation=True, 
            max_length=512
        ).to(self.model.device)
        
        input_length = inputs["input_ids"].shape[1]
        
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,  
                temperature=temperature,
                do_sample=False,
                pad_token_id=self.tokenizer.pad_token_id,
                eos_token_id=[self.tokenizer.eos_token_id, 151645],
            )
        
        response_tokens = outputs[0][input_length:]
        answer = self.tokenizer.decode(response_tokens, skip_special_tokens=True).strip()
        
        return answer
