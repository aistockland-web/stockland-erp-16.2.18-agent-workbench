<?php
/**
 * Same-host Ollama adapter using its OpenAI-compatible stateless Responses API.
 *
 * The runtime is local and does not require a cloud API key. Model weights have
 * their own licenses; the license of the Ollama engine does not relicense them.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }

class Stockland_Agent_Ollama_Responses_Provider extends Stockland_Agent_OpenAI_Responses_Provider {
	/** Conservative feature declaration for the local OpenAI-compatible endpoint. */
	public function capabilities() {
		return array(
			'text_input' => true,
			'text_output' => true,
			'streaming' => false,
			'function_calling' => true,
			'structured_outputs' => false,
			'image_input' => Stockland_Agent_Provider_Config::ollama_vision_enabled(),
			'document_input' => false,
			'spreadsheet_input' => false,
			'audio_file_transcription' => false,
			'realtime_audio_input' => false,
			'speech_output' => false,
			'audio_interruption' => false,
			'video_file_pipeline' => false,
			'native_video_input' => false,
			'live_camera_frames' => false,
		);
	}

	/**
	 * Ollama's compatible endpoint is model-dependent. Images can be passed
	 * through only when the selected model supports vision; document/audio/video
	 * files are rejected instead of being falsely advertised as supported.
	 */
	public function run( $history, $tools, $instructions, $attachments = array() ) {
		foreach ( (array) $attachments as $attachment ) {
			if ( ! is_array( $attachment ) || 'image' !== ( $attachment['kind'] ?? '' )
				|| ! Stockland_Agent_Provider_Config::ollama_vision_enabled() ) {
				throw new RuntimeException( 'The selected local Ollama model adapter currently accepts text and image input only. Use a compatible document/audio provider for other file types.' );
			}
		}
		return parent::run( $history, $tools, $instructions, $attachments );
	}
}
