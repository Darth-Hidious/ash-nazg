//! GLiNER NER smoke test via gline-rs (pure Rust, ort/ONNX, CoreML on Mac).
use orp::params::RuntimeParameters;
use gliner::util::result::Result;
use gliner::model::{GLiNER, params::Parameters, input::text::TextInput};
use gliner::model::pipeline::token::TokenMode;

fn main() -> Result<()> {
    let base = "models/gliner-multitask-large-v0.5";
    let model = GLiNER::<TokenMode>::new(
        Parameters::default(),
        RuntimeParameters::default(),
        format!("{base}/tokenizer.json"),
        format!("{base}/onnx/model.onnx"),
    )?;
    let input = TextInput::from_str(
        &["TSMC will pause output at its Arizona fab after a cyberattack disrupted ASML's EUV shipments, threatening Apple and Nvidia."],
        &["company", "facility", "event", "product", "location"],
    )?;
    let output = model.inference(input)?;
    println!("=== GLiNER entities (text / label / span) ===");
    for seq in &output.spans {
        for s in seq {
            println!("{s:?}");
        }
    }
    Ok(())
}
